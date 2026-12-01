"""Record the original Crossfire riot and the Police −1 Nerve Staple denial."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, write_response
from ui import crossfire_drone_riot_staple_denial_contract as contract
from ui.vision import VisionError


FIELD = (247, 371, 264, 389)
TITLE = (224, 309, 801, 464)
TURN = (785, 572, 1013, 598)
ICON = (713, 629, 752, 671)
NUTRIENT_TITLE = "SET NUTRIENT ACCUMULATED"
FACE = {(28, 80, 99), (103, 91, 181), (104, 140, 196), (120, 164, 212)}
BLUE_TEXT = (92, 124, 188)
TURN_COPY = (
    ("OPERATIONS DIRECTOR", (409, 260, 630, 278)),
    ("SOME OF OUR UNITS HAVE NOT YET MOVED THIS TURN. DO YOU REALLY WANT TO", (267, 286, 750, 309)),
    ("END THE TURN NOW?", (267, 309, 750, 332)),
)
TURN_ACTIONS = (
    ("cancel", "CANCEL.", (266, 339, 754, 361)),
    ("yes", "YES, END THE TURN.", (266, 361, 754, 385)),
    ("ok", "OK", (266, 390, 754, 414)),
)
DIALOG_COPY = {
    "turn-confirmation": TURN_COPY,
    "turn-yes": TURN_COPY,
    "nutrient-warning": (
        ("PSYCH CHAPLAIN", (420, 260, 631, 278)),
        ("GAIA'S LANDING IS RUNNING LOW ON NUTRIENTS AND IS NOT PRODUCING", (386, 288, 841, 309)),
        ("ENOUGH TO MEET ITS CITIZENS' NEEDS!", (386, 309, 841, 331)),
    ),
    "drone-riot": (
        ("PSYCH CHAPLAIN", (420, 260, 631, 278)),
        ("DRONE RIOTS AT GAIA'S LANDING! NON-ESSENTIAL BASE FUNCTIONS", (386, 288, 841, 309)),
        ("SUSPENDED.", (386, 309, 841, 331)),
    ),
    "staple-denied": (
        ("OPERATIONS DIRECTOR", (398, 293, 637, 315)),
        ("THE PEOPLE WILL NOT STAND FOR A NERVE STAPLING! TO ACCOMPLISH SUCH", (384, 320, 849, 342)),
        ("AN ATROCITY, WE WILL NEED TO INCREASE OUR POLICE RATING.", (384, 342, 849, 363)),
    ),
}
DIALOG_ACTIONS = {
    "turn-confirmation": TURN_ACTIONS,
    "turn-yes": TURN_ACTIONS,
    "nutrient-warning": (
        ("zoom", "ZOOM TO BASE CONTROL", (177, 418, 846, 441)),
        ("suppress-warning", "DON'T SHOW AS POPUP", (178, 470, 510, 495)),
        ("ok", "OK", (512, 470, 844, 495)),
    ),
    "drone-riot": (("ok", "OK", (175, 421, 844, 445)),),
    "staple-denied": (("ok", "OK", (176, 453, 845, 479)),),
}


def words(text):
    return re.findall(r"[A-Z0-9]+", text.upper().replace("’", "'").replace("'", ""))


def has_text(actual, expected):
    return f" {' '.join(words(expected))} " in f" {' '.join(words(actual))} "


def same_form_digits(image, reference):
    """PNG-only comparison against an operator-confirmed stock-20 frame."""
    if image.size != reference.size or image.size != tuple(contract.SIZE):
        return False
    glyph = image.convert("RGB").crop(FIELD)
    return len(set(glyph.getdata())) > 1 and glyph.tobytes() == reference.convert("RGB").crop(FIELD).tobytes()


def ocr_crop(ocr, image, box, mode=11):
    crop = image.crop(box)
    ocr.tess.TessBaseAPISetPageSegMode(ocr.handle, mode)
    try:
        return ocr.text(crop.resize((crop.width * 4, crop.height * 4)))
    finally:
        ocr.tess.TessBaseAPISetPageSegMode(ocr.handle, 7)


def rect(image, region, predicate):
    mask = image.crop(region).convert("RGB")
    points = [(index % mask.width, index // mask.width)
              for index, pixel in enumerate(mask.getdata()) if predicate(pixel)]
    if not points:
        raise VisionError(f"No matching original pixels in {region}")
    xs, ys = zip(*points)
    return [region[0] + min(xs), region[1] + min(ys), region[0] + max(xs) + 1, region[1] + max(ys) + 1]


def element(identity, label, box):
    return {"id": identity, "label": label, "bounds": box, "space": "viewport-pixels-top-left"}


def button(image, ocr, identity, label, region):
    from ui.workshop_police_city_effect_original import WORKSHOP

    bounds = rect(image, region, lambda pixel: pixel in FACE)
    left, top, right, bottom = bounds
    glyph = WORKSHOP.glyph(image, ocr, identity + "-label", (left + 5, top + 2, right - 5, bottom - 2), (0, 0, 0))
    if glyph["label"] != label:
        raise VisionError(f"Original button {identity} reads {glyph['label']!r}")
    return element(identity, label, bounds), glyph


def dialog_paint(image, ocr, phase):
    from ui.workshop_police_city_effect_original import WORKSHOP

    locations = []
    for index, (label, region) in enumerate(DIALOG_COPY[phase]):
        identity = "dialog-title" if index == 0 else f"dialog-line-{index}"
        glyph = WORKSHOP.glyph(image, ocr, identity, region, BLUE_TEXT)
        if glyph["label"] != label:
            raise VisionError(f"Unverified original {phase} text: {glyph['label']!r}")
        locations.append(glyph)
    evidence = {"matched_text": [item["label"] for item in locations]}
    for identity, label, region in DIALOG_ACTIONS[phase]:
        locations.extend(button(image, ocr, identity, label, region))
    if phase == "turn-yes":
        x, y = contract.CONTROLS["turn-confirmation"][0]
        if sum(pixel in {(104, 140, 196), (120, 164, 212)}
               for pixel in image.crop((x - 90, y - 8, x + 120, y + 8)).getdata()) < 100:
            raise VisionError("Original Yes row is not visibly selected")
        evidence["selected"] = "YES, END THE TURN."
    if phase == "drone-riot":
        portrait = rect(image, (175, 270, 382, 420), lambda rgb: rgb[0] >= 100 and rgb[0] > 2 * max(rgb[1:]))
        if portrait[2] - portrait[0] < 8 or portrait[3] - portrait[1] < 8:
            raise VisionError("Original red riot portrait could not be measured")
        locations.append(element("riot-portrait", "Red riot portrait", portrait))
    return locations, evidence, "yes" if phase == "turn-confirmation" else "ok"


class Recorder:
    def __init__(self, driver, vision, directory, source, calibration):
        from state_trace import world_locations_original
        from ui import workshop_police_city_effect_original
        from ui import workshop_tooltips_original

        self.driver, self.vision, self.directory = driver, vision, directory
        self.police, self.tiles, self.tooltips = (
            workshop_police_city_effect_original, world_locations_original, workshop_tooltips_original)
        self.ocr = vision.vision
        self.source, self.calibration = source, calibration
        self.trace = []

    def state(self):
        return self.police.native(self.driver, {"screen": "map"})

    def frame(self, name):
        path = self.directory / f"{name}.png"
        self.driver.snapshot(path)
        with self.ocr.Image.open(path) as raw:
            image = raw.convert("RGB")
        if image.size != tuple(contract.SIZE):
            raise VisionError("Original viewport is not 1024×768")
        return image

    def wait(self, name, reader):
        deadline = time.monotonic() + 22
        while True:
            try:
                image = self.frame(name)
                return image, reader(image)
            except VisionError as error:
                if time.monotonic() >= deadline:
                    raise ProtocolError(f"{name}: {error}. Private frame retained for calibration.") from error
                time.sleep(.25)

    def key(self, key):
        self.police.START.base.raw_key(self.driver, key)
        time.sleep(.45)

    def click(self, point):
        self.driver.click(*point)
        time.sleep(.45)

    def city(self, state):
        row, = (row for row in state["world"]["bases"] if row["owner"] == 1)
        return row

    def prep_nutrient(self, stock):
        from ui import base_resource_hud_original as resource
        from ui.classic_city_governor_original import strip

        def world_guard(expected, editor):
            current = self.state()
            contract.require(current["world"] == expected and current["garrison"] == []
                             and current["editor"] == {"active": editor, "used": True},
                             "Original nutrient preparation changed an unrelated world field")
            return current

        def open_form(phase):
            native = self.state()
            _, (layout, _) = self.wait(f"{phase}-resource", lambda image: self.police.render(
                image, self.ocr, native, {"screen": "resource", "editor": True}))
            edit, = (row for row in layout["elements"] if row["id"] == "edit-base")
            self.click(self.tooltips.center(edit["bounds"]))

            def nutrient_label(image):
                self.police.render(image, self.ocr, native, {"screen": "population-menu"})
                box = (494, 589, 748, 608)
                glyph = self.police.WORKSHOP.glyph(image, self.ocr, "edit-nutrient", box, (176, 212, 235))
                if glyph["label"] != "EDIT NUTRIENT":
                    raise VisionError("Actual Edit Nutrient row is absent")
                return glyph

            _, glyph = self.wait(f"{phase}-menu", nutrient_label)
            self.click(self.tooltips.center(glyph["bounds"]))
            return self.wait(phase, self.nutrient_title)[0]

        expected = deepcopy(self.source["world"])
        baseline = self.city(self.source)["raw_nutrients"]
        contract.require(baseline != stock, "The nutrient edit must produce a changed native readback")
        for key in ("Escape", "ctrl+k", "Return"):
            self.key(key)
        self.click((384, 309))
        world_guard(expected, True)
        open_form("nutrient-before")
        for digit in str(stock):
            self.key(digit)
        self.key("Return")
        self.city({"world": expected})["raw_nutrients"] = stock
        changed = world_guard(expected, True)
        self.save("nutrient-native-changed", changed)
        confirmed = open_form("nutrient-reopened")
        glyph = ocr_crop(self.ocr, confirmed, FIELD, 7).strip()
        if re.fullmatch(r"[0-9]+", glyph) and int(glyph) != stock:
            raise ProtocolError(f"Original nutrient field disagrees with native readback: {glyph}")
        if not re.fullmatch(r"[0-9]+", glyph):
            if self.calibration is None:
                raise ProtocolError("Nutrient digits unreadable. Calibrate with the retained same-form stock-20 PNG.")
            with self.ocr.Image.open(self.calibration) as reference:
                contract.require(reference.format == "PNG", "Nutrient calibration must be an unedited PNG")
                self.nutrient_title(reference.convert("RGB"))
                contract.require(same_form_digits(confirmed, reference), "Verified nutrient PNG field does not match")
        self.save("nutrient-readback", {"native_before": baseline, "native_after": stock,
                                         "method": "glyph-ocr" if glyph.isdecimal() else "same-form-png"})
        cancel, _ = button(confirmed, self.ocr, "cancel", "CANCEL", (511, 408, 860, 435))
        self.click(self.tooltips.center(cancel["bounds"]))
        for key in ("Escape", "ctrl+k", "Return"):
            self.key(key)
        self.click((384, 309))
        world_guard(expected, False)
        _, governor = self.wait("governor-on", lambda image: strip(image, self.ocr, True, None))
        self.click(self.tooltips.center(governor["governor"]["bounds"]))
        self.tooltips.move(self.driver, (10, 10))
        image, _ = self.wait("governor-off", lambda image: strip(image, self.ocr, False, None))
        self.police.city_controls(image, self.ocr, "resource")
        left, _ = resource.read_label(self.ocr, image, "nutrients_left")
        right, _ = resource.read_label(self.ocr, image, "nutrients_right")
        flow = re.fullmatch(r"(\d{3})\s*-\s*(\d{3})\s*=?", left)
        balance = re.fullmatch(r"=?\s*([+-]?\d{3})", right)
        contract.require(flow and balance, "Original Resource nutrient row is unreadable")
        intake, used = map(int, flow.groups())
        net = int(balance[1])
        contract.require(used == 16 and intake - used == net and stock > max(0, -net),
                         "Original nutrient budget differs from this deficit-reserve route")
        self.click((638, 309))
        _, (_, psych) = self.wait("stocked-psych", lambda image: self.police.psych_locations(image, self.ocr, 8))
        contract.require(psych == self.source["psych"] and self.state()["world"] == expected,
                         "Original Psych or census changed while preparing the turn")
        self.key("Escape")
        return {"requested": stock, "before": baseline, "after": stock, "intake": intake,
                "consumption": used, "net": net, "psych": psych}

    def nutrient_title(self, image):
        if not has_text(ocr_crop(self.ocr, image, TITLE), NUTRIENT_TITLE):
            raise VisionError("Actual SET NUTRIENT ACCUMULATED title is absent")

    def save(self, name, value):
        (self.directory / f"{name}.json").write_text(canonical(value) + "\n")

    def stage(self, phase, reader):
        image, (locations, evidence, target) = self.wait(phase, reader)
        native = self.state()
        terrain = self.tiles.tiles_at_checkpoint(self.driver, native["world"]["map"])
        contract.require(self.state() == native, f"{phase}: native state moved during tile read")
        controls = [{"target": target, "point": list(point)} for point in contract.CONTROLS.get(phase, ())]
        row = dict(id=phase, native=native, terrain=terrain, viewport_size=list(image.size),
                   locations=locations, paint=evidence, controls=controls)
        contract.validate_phase(row)
        self.trace.append(row)
        self.save("progress", {"trace": self.trace})
        return image

    def psych(self, image):
        locations, psych = self.police.psych_locations(image, self.ocr, 8)
        return locations, {"psych": psych}, None

    def capture(self, stock):
        self.stage("empty-garrison", self.psych)
        food = self.prep_nutrient(stock)

        def ready(image):
            self.vision.require_text(image, TURN, "TURN COMPLETE")
            box = rect(image, (780, 569, 1019, 598), lambda pixel: pixel == (228, 104, 24))
            return [element("turn", "TURN COMPLETE", box)], {"food": food}, "turn"

        self.stage("turn-ready", ready)
        for action in ("turn-ready", "turn-confirmation", "turn-yes", "nutrient-warning", "drone-riot"):
            point, = contract.CONTROLS[action]
            self.click(point)
            phase = contract.PHASES[contract.PHASES.index(action) + 1]
            self.stage(phase, self.psych if phase == "riot-psych" else
                       lambda image: dialog_paint(image, self.ocr, phase))

        baseline = self.frame("pre-hover")
        self.tooltips.move(self.driver, (732, 650))

        def hover(image):
            for frame in self.tooltips.tooltip_frames(image, baseline):
                try:
                    items = self.tooltips.tooltip_elements(image, self.ocr, frame, {}, "staple-icon")
                except VisionError:
                    continue
                if items[0]["label"] == "NERVE STAPLE":
                    icon = rect(baseline, ICON, lambda rgb: rgb[0] >= 100 and rgb[0] > 2 * max(rgb[1:]))
                    return [element("staple-icon", "NERVE STAPLE", icon), *items], {}, "staple-icon"
            raise VisionError("Actual NERVE STAPLE tooltip did not appear")

        self.stage("staple-tooltip", hover)
        self.click((732, 650))
        self.stage("staple-denied", lambda image: dialog_paint(image, self.ocr, "staple-denied"))
        self.click((510, 465))
        self.stage("denial-closed", self.psych)
        return {"space": "viewport-pixels-top-left", "size": list(contract.SIZE), "trace": self.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    parser.add_argument("--confirmed-nutrient-png", type=Path)
    args = parser.parse_args()
    case = contract.validate_request(load_request(), read_json(contract.CASES))
    from ui import workshop_police_city_effect_original as police

    suite = read_json(police.CASES)
    prefix_case, = suite["cases"]
    prefix_archive = police.HERE / "observations/smacx-gog-2.0-design-workshop-police-city-effect.json"
    record = read_json(prefix_archive)
    accepted = validate_observations(record, suite)[case["input"]["prefix"]]
    stop, = (i for i, step in enumerate(prefix_case["input"]["steps"]) if step["id"] == case["input"]["through"])
    prefix = dict(prefix_case["input"], steps=prefix_case["input"]["steps"][:stop + 1])
    expected = dict(accepted, trace=accepted["trace"][:stop + 1])
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="riot-staple-denial-", dir=args.artifacts))
    print(f"Private original frames and census: {directory}", file=sys.stderr, flush=True)
    with ExitStack() as cleanup:
        observer = police.START.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = police.START.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        driver = police.START.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        terrain, source, _, observed = police.capture(driver, observer, vision, directory, prefix)
        reference = record["reference"]
        contract.require(observed == expected and record["repeat"] >= 2
                         and sha256(terrain).hexdigest() == reference["map_sha256"]
                         and source == reference["gaian_source"]
                         and all(driver.metadata[key] == reference[key] for key in
                                 ("executable_sha256", "assets_sha256", "engine_version")),
                         "Original policing prefix, source or game identity differs from archive")
        runner = Recorder(driver, vision, directory, observed["trace"][-1], args.confirmed_nutrient_png)
        output = runner.capture(case["input"]["reserve"])
        contract.validate_output(output)
        digest = sha256(reference["adapter_sha256"].encode("ascii"))
        for path in (Path(__file__), Path(contract.__file__), contract.CASES, prefix_archive):
            digest.update(path.read_bytes())
        metadata = dict(driver.metadata, contract=case["algorithm"], adapter_sha256=digest.hexdigest(),
                        prefix_archive_sha256=sha256(prefix_archive.read_bytes()).hexdigest(),
                        range="observed Police minus one denial only", map_sha256=reference["map_sha256"])
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as failure:
        print(f"Original riot denial capture stopped: {failure}", file=sys.stderr)
        raise SystemExit(1) from failure
