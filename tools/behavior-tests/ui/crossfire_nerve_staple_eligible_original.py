"""Replay a fresh approved denial, then record original Staple cancel and accept."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, write_response
from ui import crossfire_nerve_staple_eligible_contract as contract
from ui.vision import VisionError


ELIGIBLE = "NERVE STAPLE CITIZENS OF GAIA'S LANDING (ATROCITY)?"
CONFIRMED = (
    "CITIZENS OF GAIA'S LANDING NERVE STAPLED!",
    "NO DRONE RIOTS WILL OCCUR AT GAIA'S LANDING FOR AT LEAST 10 TURNS",
    "VULNERABILITY TO MIND CONTROL HALVED",
)
ICON = (713, 629, 752, 671)
YES = "TEACH THOSE DRONES A LESSON"


class Extension:
    def __init__(self, base, denial, menu, social):
        self.base, self.denial, self.menu, self.social = base, denial, menu, social
        self.driver, self.ocr = base.driver, base.ocr
        self.trace = [base.trace[-1]]
        self.inputs = []

    def stage(self, name, reader):
        image, (locations, paint) = self.base.wait(name, reader)
        native = self.base.state()
        terrain = self.base.tiles.tiles_at_checkpoint(self.driver, native["world"]["map"])
        contract.require(self.base.state() == native, f"{name}: native state moved during tile read")
        row = dict(id=name, native=native, terrain=terrain, viewport_size=list(image.size),
                   locations=locations, paint=paint)
        contract.validate_phase(row)
        self.trace.append(row)
        self.base.save("eligible-progress", {"trace": self.trace})
        return image, locations

    def click(self, point, target):
        contract.require(self.denial.contract.contains(target["bounds"], point),
                         f"Click {point} falls outside measured {target['label']}")
        self.base.click(point)
        self.inputs.append(dict(after=self.trace[-1]["id"], viewport_point=list(point),
                                control=target["label"], control_bounds=target["bounds"]))

    def key(self, key):
        self.base.key(key)
        self.inputs.append(dict(after=self.trace[-1]["id"], key=key))

    def text(self, image, label, region, mode=11):
        if not self.denial.has_text(self.denial.ocr_crop(self.ocr, image, region, mode), label):
            raise VisionError(f"Original {label!r} is not legible in {region}")

    def ink(self, image, key, label, region, color):
        item = self.base.police.WORKSHOP.glyph(image, self.ocr, key, region, color)
        if not self.denial.has_text(item["label"], label):
            raise VisionError(f"Original {key} read {item['label']!r}, expected {label!r}")
        return item

    def yes_ink(self, image, region):
        mask = self.base.police.WORKSHOP.stock.label_mask(image, region, (0, 0, 0), self.ocr)
        if mask is None:
            raise VisionError("Original Yes glyph has no ink")
        readings = [self.ocr.text(mask.resize((mask.width * scale, mask.height * scale),
                                              self.ocr.Image.Resampling.LANCZOS))
                    for scale in (4, 5, 6)]
        if sum(self.denial.has_text(reading, YES) for reading in readings) < 2:
            raise VisionError("Original Yes wording is not confirmed across scales")
        box = self.denial.rect(image, region, lambda pixel: pixel == (0, 0, 0))
        return self.denial.element("yes-label", YES, box)

    def menu_button(self, image):
        label = self.ink(image, "menu-label", "MENU", (17, 527, 106, 551), (228, 104, 24))
        plate = self.denial.rect(image, (14, 524, 108, 553), lambda p: p == (228, 104, 24))
        return self.denial.element("menu", label["label"], plate)

    def technology(self, image, selected, discovered=False):
        self.text(image, "EDIT TECHNOLOGIES (GAIANS)", (370, 232, 655, 262))
        # Acknowledging the discovery scrolls the original list to place
        # Doctrine: Loyalty on its last visible row.
        top, bottom = (476, 497) if discovered else (307, 326)
        row = self.ink(image, "loyalty-label", "DOCTRINE: LOYALTY", (130, top, 760, bottom), (0, 0, 0))
        palette = {(104, 140, 196), (120, 164, 212)}
        actual = image.getpixel((740, (top + bottom) // 2)) in palette
        if selected is not None and actual != selected:
            raise VisionError("Original Doctrine: Loyalty selection differs")
        plate = self.denial.rect(image, (124, top - 1, 876, bottom + 1), lambda p: p in self.denial.FACE)
        toggle, _ = self.denial.button(image, self.ocr, "toggle", "TOGGLE", (385, 508, 639, 532))
        done, _ = self.denial.button(image, self.ocr, "done", "DONE", (643, 508, 898, 532))
        locations = [self.denial.element("loyalty", row["label"], plate), row, toggle, done]
        if discovered:
            locations.append(self.ink(image, "discovered", "DISCOVERED", (764, top, 873, bottom), (0, 0, 0)))
        return locations, {"selected": actual, "discovered_label_measured": discovered}

    def breakthrough(self, image):
        headline = self.ink(image, "discovery-headline", "OUR RESEARCHERS HAVE MADE A BREAKTHROUGH",
                            (300, 100, 727, 121), (104, 140, 196))
        name = self.ink(image, "discovery-name", "DOCTRINE: LOYALTY", (324, 127, 701, 178), (218, 134, 119))
        ok, glyph = self.denial.button(image, self.ocr, "ok", "OK", (246, 644, 778, 673))
        return [name, ok, glyph, headline], {"technology": name["label"]}

    def politics(self, image, model):
        opened, draft, factions = self.social.read_social(self.driver)
        if not opened or draft["models"][0] != model or draft["ratings"][contract.POLICE] != (-1, 1)[model]:
            raise VisionError("Original Social Engineering draft has not settled")
        panel = self.social_paint.labeled_buttons(image, self.base.vision)
        state = panel["police-state"]
        if state["label"] != "POLICE STATE" or state["highlighted"] != bool(model):
            raise VisionError("Original Police State plate disagrees with draft")
        value = (-1, 1)[model]
        # The full-window reader identifies the POLICE row. Read its numeric
        # part independently, including the green positive-delta draft paint.
        police = panel["rating-police"]
        if police["label"] != "POLICE":
            raise VisionError("Original POLICE row is absent")
        left, top, right, bottom = police["bounds"]
        number = self.ink(image, "police-value", f"{value:+d}", (right - 28, top + 1, right, bottom - 1),
                          (0, 255, 0) if model else (0, 0, 0))
        if number["label"].strip() != f"{value:+d}":
            raise VisionError(f"Original Police numeral {number['label']!r} differs from {value:+d}")
        if panel["ok"]["label"] != "OK":
            raise VisionError("Original Social Engineering OK is absent")
        return [self.denial.element(key, panel[key]["label"], panel[key]["bounds"])
                for key in ("police-state", "rating-police", "ok")] + [number], {
                    "draft": draft, "active_police": factions["1"]["ratings"][contract.POLICE]}

    def psych(self, image):
        locations, psych = self.base.police.psych_locations(image, self.ocr, 8)
        icon = self.denial.rect(image, ICON, lambda p: p[0] >= 100 and p[0] > 2 * max(p[1:]))
        if not self.denial.contract.contains(icon, (732, 650)):
            raise VisionError("Original red city icon does not cover the measured hover point")
        return [*locations, self.denial.element("staple-icon", "Red city icon", icon)], {
            "psych": psych, "icon_sha256": sha256(image.crop(ICON).tobytes()).hexdigest()}

    def choice(self, image, selected):
        heading = self.ink(image, "eligible-title", ELIGIBLE, (382, 294, 743, 320), self.denial.BLUE_TEXT)
        no_region, yes_region, ok_region = (180, 424, 841, 448), (180, 448, 841, 472), (180, 477, 841, 501)
        no_box, yes_box = [self.denial.rect(image, area, lambda p: p in self.denial.FACE)
                           for area in (no_region, yes_region)]
        no = self.ink(image, "no-label", "THAT IS A SERIOUS ATROCITY", (188, 429, 815, 445), (0, 0, 0))
        yes = self.yes_ink(image, (188, 451, 815, 467))
        ok, glyph = self.denial.button(image, self.ocr, "ok", "OK", ok_region)
        highlights = {(104, 140, 196), (120, 164, 212)}
        if [image.getpixel((800, y)) in highlights for y in (436, 458)] != [selected == "no", selected == "yes"]:
            raise VisionError("Original Staple choice highlight differs")
        portrait = self.denial.rect(image, (177, 270, 382, 419), lambda p: p[0] >= 100 and p[0] > 2 * max(p[1:]))
        if portrait[2] - portrait[0] < 8 or portrait[3] - portrait[1] < 8:
            raise VisionError("Original Staple dialog portrait is not visible")
        return [heading, no, yes, ok, glyph, self.denial.element("no", "NO", no_box),
                self.denial.element("yes", yes["label"], yes_box),
                self.denial.element("portrait", "Red portrait", portrait)], {"selected": selected}

    def confirmation(self, image):
        title = self.ink(image, "confirmation-title", "OPERATIONS DIRECTOR", (402, 291, 633, 315), self.denial.BLUE_TEXT)
        regions = ((382, 319, 850, 341), (382, 340, 850, 361), (382, 361, 850, 380))
        lines = [self.base.police.WORKSHOP.glyph(image, self.ocr, f"confirmation-line-{index}", region,
                                               self.denial.BLUE_TEXT) for index, region in enumerate(regions, 1)]
        body = " ".join(line["label"] for line in lines)
        if not all(self.denial.has_text(body, label) for label in CONFIRMED):
            raise VisionError(f"Original city command confirmation differs: {body!r}")
        ok, glyph = self.denial.button(image, self.ocr, "ok", "OK", (176, 452, 847, 478))
        portrait = self.denial.rect(image, (175, 319, 382, 441), lambda p: p[0] >= 100 and p[0] > 2 * max(p[1:]))
        return [title, *lines, ok, glyph, self.denial.element("portrait", "Red portrait", portrait)], {
            "result": "original-confirmation-alert", "statement": list(CONFIRMED)}

    def capture(self):
        from ui import social_widget_tree_original as social_paint

        self.social_paint = social_paint
        self.key("Escape")
        # Escape is used exactly once, while the verified denial-closed city
        # is still mounted. Never use it to close a map menu.
        self.base.wait("eligible-map", self.menu_button)
        self.key("ctrl+k")
        contract.require(self.base.state()["editor"] == {"active": True, "used": True},
                         "Original editor did not reactivate")
        self.open_tech_menu()
        self.base.wait("technology-initial", lambda image: self.text(
            image, "EDIT TECHNOLOGIES (GAIANS)", (370, 232, 655, 262)))
        for _ in range(2):
            self.key("Next")
        _, items = self.stage("technology-row", lambda image: self.technology(image, None))
        self.click((203, 317), items[0])
        _, items = self.stage("technology-selected", lambda image: self.technology(image, True))
        self.click((510, 520), items[2])
        _, items = self.stage("loyalty-breakthrough", self.breakthrough)
        self.click((510, 658), items[1])
        _, items = self.stage("loyalty-discovered", lambda image: self.technology(image, None, True))
        self.click((770, 520), items[3])
        image, button = self.base.wait("technology-done", self.menu_button)
        if self.menu.read(image) is not None:
            self.click((62, 540), button)
        self.base.tooltips.move(self.driver, (10, 10))
        self.base.wait("menu-closed", self.closed_map)
        self.key("ctrl+k")
        contract.require(self.base.state()["editor"] == {"active": False, "used": True},
                         "Original editor did not deactivate")
        self.key("e")
        _, items = self.stage("police-before", lambda image: self.politics(image, 0))
        self.click((363, 240), items[0])
        _, items = self.stage("police-draft", lambda image: self.politics(image, 1))
        self.click((345, 525), items[2])
        _, items = self.stage("second-turn-ready", self.turn_ready)
        self.click((890, 584), items[0])
        for phase, prior_name, point, target in (
            ("second-turn-confirmation", "turn-confirmation", (370, 373), "yes"),
            ("second-turn-yes", "turn-yes", (510, 402), "ok"),
            ("second-nutrient-warning", "nutrient-warning", (675, 481), "ok"),
            ("second-riot", "drone-riot", (510, 432), "ok"),
        ):
            _, items = self.stage(phase, lambda image: self.denial.dialog_paint(image, self.ocr, prior_name)[:2])
            self.click(point, next(item for item in items if item["id"] == target))
        baseline, items = self.stage("eligible-psych", self.psych)
        pre_choice = self.trace[-1]
        icon = items[-1]
        self.base.tooltips.move(self.driver, (732, 650))
        self.inputs.append(dict(after=self.trace[-1]["id"], hover_viewport_point=[732, 650],
                                control=icon["label"], control_bounds=icon["bounds"]))

        def hover(image):
            for frame in self.base.tooltips.tooltip_frames(image, baseline):
                try:
                    painted = self.base.tooltips.tooltip_elements(image, self.ocr, frame, {}, "staple-icon")
                except VisionError:
                    continue
                if painted[0]["label"] == "NERVE STAPLE":
                    return [icon, *painted], {"command": "NERVE STAPLE"}
            raise VisionError("Original NERVE STAPLE tooltip is absent")

        self.stage("staple-tooltip", hover)
        self.click((732, 650), icon)
        _, items = self.stage("staple-default-no", lambda image: self.choice(image, "no"))
        self.click((510, 489), items[3])
        self.base.tooltips.move(self.driver, (10, 10))
        _, items = self.stage("staple-cancelled", self.psych)
        contract.validate_cancel(pre_choice, self.trace[-1])
        self.click((732, 650), items[-1])
        _, items = self.stage("staple-reopened", lambda image: self.choice(image, "no"))
        self.click((370, 459), items[-2])
        _, items = self.stage("staple-yes", lambda image: self.choice(image, "yes"))
        self.click((510, 489), items[3])
        self.stage("staple-confirmed", self.confirmation)
        return {"space": "viewport-pixels-top-left", "size": list(self.denial.contract.SIZE),
                "inputs": self.inputs, "trace": self.trace}

    def open_tech_menu(self):
        from ui import ingame_menu_locations_original as menus

        _, button = self.base.wait("pre-menu", self.menu_button)
        self.click((62, 540), button)

        def item(image, label):
            panel = menus.observe(image, self.menu)
            rows = panel["headers"] if label == "SCENARIO" else (panel["child"] or {}).get("rows", [])
            matches = [row for row in rows if row.get("label") == label]
            if len(matches) != 1:
                raise VisionError(f"Original {label} menu row is absent")
            return matches[0]

        _, scenario = self.base.wait("scenario-menu", lambda image: item(image, "SCENARIO"))
        self.click((53, 466), scenario)
        _, tech = self.base.wait("technology-menu", lambda image: item(image, "EDIT TECHNOLOGY..."))
        self.click((237, 129), tech)

    def closed_map(self, image):
        if self.menu.read(image) is not None:
            raise VisionError("Original gameplay menu remains open")
        self.menu_button(image)

    def turn_ready(self, image):
        self.closed_map(image)
        self.base.vision.require_text(image, self.denial.TURN, "TURN COMPLETE")
        box = self.denial.rect(image, (780, 569, 1019, 598), lambda p: p == (228, 104, 24))
        return [self.denial.element("turn", "TURN COMPLETE", box)], {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--confirmed-nutrient-png", type=Path)
    args = parser.parse_args()
    case = contract.validate_request(load_request())
    denial_case, expected, reference = contract.approved_inputs(contract.ROOT, case["input"])
    from ui import crossfire_drone_riot_staple_denial_original as denial
    from ui import ingame_menu_vision, social_engineering_original as social
    from ui import workshop_police_city_effect_original as police

    denial.contract.validate_output(expected)
    suite = read_json(police.CASES)
    prefix_case, = suite["cases"]
    record = read_json(police.HERE / "observations/smacx-gog-2.0-design-workshop-police-city-effect.json")
    accepted = validate_observations(record, suite)[denial_case["input"]["prefix"]]
    stop, = (i for i, step in enumerate(prefix_case["input"]["steps"]) if step["id"] == denial_case["input"]["through"])
    prefix = dict(prefix_case["input"], steps=prefix_case["input"]["steps"][:stop + 1])
    expected_prefix = dict(accepted, trace=accepted["trace"][:stop + 1])
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="nerve-staple-eligible-", dir=args.artifacts))
    print(f"Private eligible route frames and census: {directory}", file=sys.stderr, flush=True)
    with ExitStack() as cleanup:
        observer = police.START.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = police.START.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        menu = ingame_menu_vision.IngameMenuVision()
        cleanup.callback(menu.close)
        driver = police.START.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        terrain, source, _, observed = police.capture(driver, observer, vision, directory, prefix)
        contract.require(observed == expected_prefix and sha256(terrain).hexdigest() == reference["map_sha256"]
                         and source == record["reference"]["gaian_source"]
                         and all(driver.metadata[key] == reference[key] for key in
                                 ("executable_sha256", "assets_sha256", "engine_version")),
                         "Original source or policing prefix differs from the accepted denial fixture")
        base = denial.Recorder(driver, vision, directory, observed["trace"][-1], args.confirmed_nutrient_png)
        replay = base.capture(denial_case["input"]["reserve"])
        denial.contract.validate_output(replay)
        contract.require(replay == expected, "Fresh original denial does not match the accepted native/render trace")
        output = Extension(base, denial, menu, social).capture()
        contract.validate_output(output)
        digest = sha256(reference["adapter_sha256"].encode("ascii"))
        for path in (Path(__file__), Path(contract.__file__), contract.CASES):
            digest.update(path.read_bytes())
        metadata = dict(driver.metadata, contract=case["algorithm"], adapter_sha256=digest.hexdigest(),
                        denial_adapter_sha256=reference["adapter_sha256"],
                        denial_archive_sha256=case["input"]["denial_archive_sha256"], map_sha256=reference["map_sha256"])
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as failure:
        print(f"Original eligible Staple capture stopped: {failure}", file=sys.stderr)
        raise SystemExit(1) from failure
