#!/usr/bin/env python3
"""Capture the original Sea Colony Pod decision at a declared deep-ocean site."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace.world_locations_original import tiles_at_checkpoint
from ui import workshop_sea_colony_original as sea
from ui.vision import VisionError

CASES = Path(__file__).with_name('cases') / 'colony-deep-ocean-found.json'
MAP_STAGES = {'initial', 'attempt-adjacent-base', 'launch-offshore', 'confirm-sea-base', 'close-founded-city'}
RECORDED = MAP_STAGES | {'apply-sea-colony', 'select-authored-pod', 'open-found-name', 'cancel-found-name',
                        'reopen-found-name', 'dismiss-founding', 'close-monument-gallery', 'acknowledge-founding'}


def fingerprint():
    digest = sha256(sea.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, Path(sys.modules[tiles_at_checkpoint.__module__].__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare_map(driver, fixture, declared):
    metadata = sea.private_source(driver, fixture)
    path = driver.work / 'game/maps/PLANET.MP'
    original = path.read_bytes()
    x, y = declared['tile']
    if (x, y) != sea.SITE or declared['fixture'] != sea.CASES.stem:
        raise ProtocolError('Original deep-ocean input must use the existing coastal route and founding tile')
    offset = sea.coast.MAP_TERRAIN_START + sea.coast.world_locations.MAP_RECORD_BYTES * (y * 20 + x // 2) + 1
    if original[offset] != declared['baseline_contour'] or sha256(original).hexdigest() != metadata['map_sha256']:
        raise ProtocolError('Original coastal map source does not match the declared baseline')
    modified = original[:offset] + bytes([declared['declared_contour']]) + original[offset + 1:]
    path.write_bytes(modified)
    return dict(metadata, baseline_map_sha256=metadata['map_sha256'], map_sha256=sha256(modified).hexdigest())


def deep_ocean_paint(vision, frame):
    with vision.Image.open(frame) as source:
        image = source.convert('RGB')
    ocr, green = vision.vision, sea.GUN.common.GREEN
    coordinate_box = (180, 675, 240, 695)
    point = sea.GUN.common.text(image, coordinate_box, green, ocr, compact=True)
    if point != '(23,67)':
        raise VisionError('Original Sea Colony coordinate does not match the deep-ocean tile')
    return [sea.source_text(image, ocr, 'selected-pod', (8, 636, 134, 654), green, 'SEA COLONY POD'),
            sea.source_text(image, ocr, 'ocean', (143, 620, 237, 637), green, 'OCEAN'),
            sea.source_text(image, ocr, 'depth', (143, 636, 237, 652), green, 'DEPTH: 1162M'),
            sea.element('inspected-tile', 'text', point, sea.bounds(image, coordinate_box, {green}), 'glyph-pixels'),
            sea.element('pod-hull', 'image', 'Sea Colony Pod hull',
                        sea.bounds(image, (686, 287, 764, 322), {(42, 49, 48), (72, 88, 88), (56, 64, 64), (64, 76, 76)}),
                        'painted-illustration', runtime_id=sea.UNIT)]


def capture(args, directory, declared):
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (1 << 30):
        raise ProtocolError('Original private runtime requires 4 GiB scratch available')
    prefix = read_json(sea.CASES)['cases'][0]['input']
    with ExitStack() as stack:
        observer = sea.START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = sea.START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = sea.GUN.IngameMenuVision()
        stack.callback(reader.close)
        driver = sea.START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        metadata = prepare_map(driver, prefix['fixture'], declared)
        sea.START.setup(driver, observer, vision, directory, prefix['fixture']['seed'])
        trace, reached = [], set()
        prior, opening = None, None
        for source_step in prefix['steps']:
            step = {key: value for key, value in source_step.items() if key != 'water'}
            if 'target' in step:
                sea.GUN.COPTER.check_input(prior, step)
            sea.original.CONTROLS.send_control(driver, step['input'])
            if step['view'] == 'workshop':
                sea.original.CONTROLS.send_control(driver, ['move', 26, 32])
            stage = step['id']
            reached.add(stage)
            frame = directory / f'{stage}.png'
            point = sea.observe(driver, frame, vision, reader, step, opening, reached)
            if opening is None:
                opening = point
            if point['route_tiles'][2]['contour'] != declared['declared_contour']:
                raise ProtocolError('Original loaded ocean contour differs from its declared input')
            if stage in {'launch-offshore', 'cancel-found-name'}:
                point['locations']['elements'].extend(deep_ocean_paint(vision, frame))
            if stage in MAP_STAGES:
                point['terrain'] = tiles_at_checkpoint(driver, point['world']['map'])
            if stage in RECORDED:
                trace.append(point)
                (directory / 'private-progress.json').write_text(json.dumps(trace, indent=2) + '\n')
            prior = point
        reference = dict(driver.metadata, **metadata, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256)
    return reference, {'viewport_size': list(sea.VIEWPORT), 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original deep-ocean Colony Pod route')
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Colony Pod raw artifacts require an owner-only directory')
    directory = Path(tempfile.mkdtemp(prefix='deep-ocean-', dir=args.artifacts))
    print(f'Private original deep-ocean artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    before = fingerprint()
    reference, output = capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original deep-ocean capture source changed')
    write_response(dict(reference, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
