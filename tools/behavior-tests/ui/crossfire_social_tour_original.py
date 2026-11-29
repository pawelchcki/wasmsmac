#!/usr/bin/env python3
"""Measure the original compact Social Engineering guide and both exits."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_social_viewport_original as compact
from ui import crossfire_workshop_tour_original as guide
from ui import workshop_special_locations_original as border


CASES = Path(__file__).with_name('cases') / 'crossfire-social-tour.json'
SETUP, SMALL, SOCIAL = compact.SETUP, compact.SMALL, compact.SOCIAL
LABELS = guide.LABELS
RATES = [50, 0, 50]


def read_note(image, vision, view, search_x, face_y):
    x1, x2 = search_x
    frame = border.dialog_outline(image, (x1, max(0, face_y - 205), x2, min(600, face_y + 25)))
    left, top, right, bottom = frame
    middle = (left + right) // 2 - 1
    if bottom < face_y + 12:
        raise SETUP.VisionError('Original Social Engineering buttons fall outside the guide')
    controls = []
    for (start, end), label in zip(((left + 10, middle), (middle, right - 10)), LABELS[view], strict=True):
        area = (start, face_y - 11, end, face_y + 12)
        center = (start + end) // 2
        glyph = SETUP.text(image, vision, (center - 55, face_y - 8, center + 55, face_y + 8),
                           {(0, 0, 0)}, label)
        controls.append({'label': label, 'bounds': compact.PAINT.bounds(image, area, guide.PAINT.BUTTON),
                         'glyph_bounds': glyph['bounds']})
    region = (left + 8, top + 10, right - 9, face_y - 14)
    lines = [line for line in compact.PAINT.bands(image, region, guide.PAINT.TOUR_INK) if line[3] - line[1] >= 8]
    if not lines:
        raise SETUP.VisionError('Original Social Engineering guide has no visible message')
    return {'frame': frame, 'controls': controls,
            'text_lines': [{'bounds': line, 'paint_sha256': guide.text_fingerprint(image, line)} for line in lines]}


def painted_pointer(image, background):
    pointer_color = next(iter(guide.PAINT.TOUR_POINTER))
    recorded = [position for position, (pixel, underlying) in enumerate(
        zip(image.getdata(), background.getdata(), strict=True)
    ) if pixel == pointer_color and underlying != pointer_color]
    if not recorded:
        raise ProtocolError('Original Social Engineering guide has no painted pointer')
    width = image.width
    x = [position % width for position in recorded]
    y = [position // width for position in recorded]
    return {'bounds': [min(x), min(y), max(x) + 1, max(y) + 1], 'pixel_count': len(recorded)}


def observe(driver, image, vision, step, opening, model, allocations):
    if compact.prefs.original.native(driver) != opening:
        raise ProtocolError(f"Original Social Engineering guide changed the guarded world at {step['id']}")
    view = step['view']
    if view not in LABELS:
        sample = compact.observe(driver, image, vision, model, allocations, {
            'view': view, 'rates': RATES, 'labs_lock': False,
        })
        return {'id': step['id'], **sample}
    open_, draft, factions = SOCIAL.read_social(driver)
    if not open_:
        raise SETUP.VisionError('Original Social Engineering guide is not open')
    current = compact.allocation.allocations(driver)
    if factions != model or current != allocations:
        raise ProtocolError('Original Social Engineering guide changed a guarded faction field')
    registration = compact.registry.read_trees(driver)
    for widget in [*registration['widgets'], *registration['allocation_widgets'], registration['allocation_owner']]:
        widget['native_client_bounds'] = widget.pop('viewport_bounds')
    note = read_note(image, vision, view, step['search_x'], step['face_y'])
    if [line['paint_sha256'] for line in note['text_lines']] != step['ink']:
        raise SETUP.VisionError(f"Original Social Engineering guide did not settle on {step['id']}")
    return {'id': step['id'], 'allocations': current, 'draft': draft, 'registration': registration, 'paint': note}


def perform(driver, action, previous):
    if action == 'e':
        compact.prefs.original.base.raw_key(driver, action)
        return
    if action == 'cancel-social':
        bounds, = [row['plate_bounds'] for row in previous['paint']['footer'] if row['label'] == 'CANCEL']
    else:
        bounds, = [row['bounds'] for row in previous['paint']['controls'] if row['label'] == action]
    SETUP.click(driver, bounds)


def capture(args, case, folder):
    spec = case['input']
    if spec['viewport'] != list(SETUP.SIZE):
        raise ProtocolError('Expected the original compact Social Engineering guide display')
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(compact.prefs.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = compact.prefs.sink.SINK
        vision = compact.prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = compact.prefs.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        world = compact.prefs.original.native(driver)
        if world != SETUP.baselines()[0]:
            raise ProtocolError('Original Social Engineering guide differs from its pinned opening')
        _, _, factions = SOCIAL.read_social(driver)
        allocations = compact.allocation.allocations(driver)
        trace = []
        for step in spec['steps']:
            if action := step.get('action'):
                perform(driver, action, trace[-1])
            frame = folder / f'{step["id"]}.png'
            trace.append(SETUP.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, world, factions, allocations)))
        restored, = (step['id'] for step in spec['steps'] if step['id'] in ('tour-complete', 'tour-ended'))
        with vision.Image.open(folder / f'{restored}.png') as surface:
            background = surface.convert('RGB')
        for step, point in zip(spec['steps'], trace, strict=True):
            if step['view'] in LABELS:
                with vision.Image.open(folder / f'{step["id"]}.png') as surface:
                    point['paint']['guide_pointer'] = painted_pointer(surface.convert('RGB'), background)
        if SMALL.device(driver) != desktop:
            raise ProtocolError('Original Social Engineering guide changed the display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': compact.prefs.spatial.VIEWPORT_SPACE, 'size': list(SETUP.SIZE),
                          'desktop': desktop, 'world': world, 'factions': factions, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the original compact Social Engineering guide cases')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-social-guide-', dir=args.artifacts))
    reference = None
    results = []
    for case in request['cases']:
        path = folder / case['id']
        path.mkdir()
        current, output = capture(args, case, path)
        if reference is not None and reference != current:
            raise ProtocolError('Original compact Social Engineering runtime changed between cases')
        reference = current
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    files = (Path(__file__), CASES, *(Path(module.__file__) for module in (
        compact, guide, border, compact.layout, compact.allocation)))
    digest = sha256(b''.join(path.read_bytes() for path in files)
                    + (compact.prefs.fingerprint() + compact.registry.fingerprint()).encode()).hexdigest()
    write_response(dict(reference, adapter_sha256=digest), results)


if __name__ == '__main__':
    main()
