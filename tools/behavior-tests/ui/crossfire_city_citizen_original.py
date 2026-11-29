#!/usr/bin/env python3
"""Measure the original compact city citizen chooser and same-year outcomes."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import tempfile

from PIL import ImageChops

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_city_rename_original as rename
from ui import first_city_governor_modes_original as governance
from ui import first_city_locations_original as original_city


CASES = Path(__file__).with_name('cases') / 'crossfire-city-citizen.json'
CITY, SETUP, SMALL, PREFS = rename.city, rename.SETUP, rename.SMALL, rename.prefs
DARK = {(0, 0, 0)}
LIT = {(104, 140, 196), (120, 164, 212)}


def frame_bounds(image, underlay):
    search = (176, 208, 622, 390)
    changed = ImageChops.difference(image, underlay).crop(search).getbbox()
    if changed is None:
        raise SETUP.VisionError('Original compact citizen chooser has no painted exterior')
    outer = [edge + offset for edge, offset in zip(changed, (*search[:2], *search[:2]), strict=True)]
    outline = rename.DIALOG.dialog_outline(image, (185, 220, 615, 385))
    if not (outer[0] < outline[0] < outline[2] < outer[2]
            and outer[1] < outline[1] < outline[3] < outer[3]):
        raise SETUP.VisionError('Original compact citizen chooser frame has not settled')
    return outer, outline


def read_chooser(image, vision, underlay, focused):
    exterior, outline = frame_bounds(image, underlay)
    title = SETUP.text(image, vision, (275, 229, 530, 246), {original_city.INK})
    title['label'] = title['label'].replace('SELECT & JOB', 'SELECT A JOB')
    if title['label'] != 'SELECT A JOB FOR THIS CITIZEN':
        raise SETUP.VisionError('Original compact citizen chooser title has not settled')
    lines = []
    for box in ((197, 261, 604, 275), (197, 277, 604, 291)):
        bounds = CITY.bounds(image, box, {original_city.INK})
        ink = bytes(int(pixel == original_city.INK) for pixel in image.crop(tuple(bounds)).getdata())
        lines.append({'bounds': bounds, 'paint_sha256': sha256(ink).hexdigest()})
    controls = {}
    for name, label, y, label_box in (
        ('worker', 'WORKER', 302, (202, 303, 259, 317)),
        ('doctor', 'DOCTOR', 322, (201, 324, 257, 340)),
    ):
        active = image.getpixel((410, y + 6)) in LIT
        if active != (label == focused):
            raise SETUP.VisionError('Original compact citizen chooser focus has not settled')
        colors = LIT if active else original_city.BUTTON - LIT
        caption = SETUP.text(image, vision, label_box, DARK, label)
        controls[name] = {'label': label, 'selected': active, 'glyph_bounds': caption['bounds'],
                          'bounds': CITY.bounds(image, (197, y - 2, 600, y + 20), colors)}
    effect = SETUP.text(image, vision, (537, 323, 597, 340), DARK, '+2 PSYCH')
    for identity, label, region, glyph in (
        ('ok', 'OK', (197, 347, 400, 370), (280, 352, 320, 367)),
        ('cancel', 'CANCEL', (400, 347, 600, 370), (450, 352, 552, 367)),
    ):
        controls[identity] = CITY.painted_button(image, vision, region, label, glyph)
    return {'exterior_bounds': exterior, 'frame': outline, 'title': title, 'text_lines': lines,
            'doctor_effect': effect, 'controls': controls}


def perform(driver, step, previous):
    control = step.get('control')
    if control == 'citizen-portrait':
        portrait = previous['paint']['lower']['content'][control]['bounds']
        SETUP.click(driver, portrait)
    elif previous['view'] == 'chooser' and control:
        SETUP.click(driver, previous['paint']['controls'][control]['bounds'])
    else:
        CITY.perform(driver, step, previous)


def observe(driver, image, vision, step, world, owner, underlay):
    if CITY.original.native(driver) != world:
        raise ProtocolError(f"Original compact citizen choice changed guarded city or actor fields at {step['id']}")
    record = governance.city_record(driver, owner)
    if record['governor_byte'] != step['governor']:
        raise SETUP.VisionError('Original compact citizen chooser governor byte has not settled')
    view = step['view']
    if view == 'chooser':
        if record['modal_state'] != 1:
            raise SETUP.VisionError('Original compact citizen chooser modal has not opened')
        result = {'view': view, 'paint': read_chooser(image, vision, underlay, step['focus'])}
    elif view == 'map' and step['governor'] == 64:
        color = PREFS.MAP_LABEL_COLOR
        project = SETUP.text(image, vision, (411, 248, 457, 258), color, 'FORMERS')
        production = {'label': f"({project['label']})",
                      'bounds': CITY.bounds(image, (403, 248, 461, 258), color),
                      'project_glyph_bounds': project['bounds'],
                      'parenthesis_glyphs': [CITY.bounds(image, region, color)
                                             for region in ((403, 248, 411, 258), (457, 248, 461, 258))]}
        paint = {
            'controls': SETUP.read_map(image, vision),
            'base_label': SETUP.text(image, vision, PREFS.MAP_LABELS[0][1], color, "GAIA'S LANDING"),
            'production_label': production,
        }
        result = {'view': view, 'native': CITY.native_window(driver, world, view), 'paint': paint}
    else:
        result = CITY.observe(driver, image, vision, dict(step, tab='resource'), world)
    return {'id': step['id'], **result, 'native_citizen_context': record}


def capture(args, case, folder):
    spec = case['input']
    if spec['viewport'] != list(SETUP.SIZE):
        raise ProtocolError('Expected the original compact citizen chooser')
    with ExitStack() as close:
        audio = close.enter_context(PREFS.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        close.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = PREFS.sink.SINK
        vision = PREFS.MenuVision()
        close.callback(vision.close)
        desktop = SMALL.device(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = CITY.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        world = CITY.original.native(driver)
        if world != SETUP.baselines()[0]:
            raise ProtocolError('Original citizen route did not start on the declared map')
        owner, = (base for base in world['bases'] if base['owner'] == 1)
        trace, underlay = [], None
        for step in spec['steps']:
            if step.get('key') or step.get('control'):
                perform(driver, step, trace[-1])
            frame = folder / f'{step["id"]}.png'
            trace.append(SETUP.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, world, owner, underlay)))
            if step['view'] == 'city':
                with vision.Image.open(frame) as raw:
                    underlay = raw.convert('RGB')
        if SMALL.device(driver) != desktop:
            raise ProtocolError('Original citizen chooser changed the display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': PREFS.spatial.VIEWPORT_SPACE, 'size': list(SETUP.SIZE),
                          'desktop': desktop, 'world': world, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact citizen scenario')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-citizen-', dir=args.artifacts))
    metadata, result = capture(args, case, folder)
    sources = (Path(__file__), CASES, Path(rename.__file__), Path(original_city.__file__), Path(governance.__file__))
    fingerprint = sha256(b''.join(path.read_bytes() for path in sources)
                         + (CITY.fingerprint() + PREFS.fingerprint()).encode()).hexdigest()
    write_response(dict(metadata, adapter_sha256=fingerprint),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
