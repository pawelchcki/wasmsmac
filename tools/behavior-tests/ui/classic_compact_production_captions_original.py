#!/usr/bin/env python3
"""Pilot the original Classic compact production-caption display preference."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_map_preferences_original as preferences


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-production-captions.json'
REFERENCE = UI / 'observations/smac-gog-2.0-classic-compact-map-preferences.json'
CLASSIC = preferences.CLASSIC
CAMERA = preferences.camera
VisionError = preferences.wide.VisionError
PRODUCTION = 'SHOW PRODUCTION WITH BASE NAMES.'


def frozen_boundary(spec):
    record = read_json(REFERENCE)
    suite = read_json(preferences.CASES)
    case, = suite['cases']
    output = validate_observations(record, suite)[case['id']]
    points = {point['id']: point for point in output['trace']}
    source = output['source']
    opening, panel = points['map'], points['reopen']
    if (source['case'] != spec['source_case'] or source['save_checkpoints'] != spec['source_checkpoints']
            or output['size'] != spec['viewport'] or opening['camera'] != panel['camera']
            or opening['world'] != panel['world']):
        raise ProtocolError('Production-caption pilot differs from the frozen source boundary')
    return record['reference'], source, opening, panel


def fingerprint():
    digest = sha256(preferences.fingerprint().encode())
    for path in (Path(__file__), CASES, REFERENCE, CLASSIC.saved.CASES, CLASSIC.source_save.SOURCE_SAVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def read_panel(image, ocr, checked, frozen):
    paint = preferences.panel(image, ocr, 'map', names=True)
    actual = [(row['label'], row['checked']) for row in paint['rows']]
    expected = [(row['label'], checked if row['label'] == PRODUCTION else row['checked'])
                for row in frozen['rows']]
    if actual != expected or paint['frame_bounds'] != frozen['frame_bounds']:
        raise VisionError('Original compact Map Preferences rows or checkbox states differ')
    return paint


def caption_regions(cities):
    return [{'city': city['label'], 'tile_xy': city['tile_xy'], 'kind': kind,
             'opening_label': city[kind]['label'], 'sample_bounds': city[kind]['bounds']}
            for city in cities for kind in ('title', 'project') if city[kind] is not None]


def caption_mask(image, box):
    return bytes(pixel == preferences.OWNED_LABEL for pixel in image.crop(box).getdata())


def measure_caption(region, mask, opening):
    left, top, right, _ = region['sample_bounds']
    width = right - left
    points = [(left + index % width, top + index // width)
              for index, value in enumerate(mask) if value]
    ink_bounds = None
    if points:
        xs, ys = zip(*points)
        ink_bounds = [min(xs), min(ys), max(xs) + 1, max(ys) + 1]
    return {**region, 'ink_bounds': ink_bounds, 'ink_pixels': sum(mask),
            'opening_ink_pixels': sum(opening),
            'matching_opening_ink_pixels': sum(a and b for a, b in zip(mask, opening, strict=True)),
            'ink_mask_sha256': sha256(mask).hexdigest()}


def read_map(image, ocr, regions, baseline):
    reader = CLASSIC.controls.Painter(image, ocr)
    hud = CLASSIC.controls.hud
    reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
    reader.glyph('commlink-label', 'COMMLINK', (684, 360, 791, 381), hud.ORANGE_TEXT, None, verify=True)
    reader.glyph('unit', 'UNITY ROVER', (39, 471, 104, 484), hud.GREEN_TEXT, None, verify=True)
    reader.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573), hud.TEAL_TEXT, None, verify=True)
    masks = [caption_mask(image, region['sample_bounds']) for region in regions]
    return {'elements': reader.elements, 'captions': [
        measure_caption(region, mask, initial)
        for region, mask, initial in zip(regions, masks, baseline if baseline is not None else masks, strict=True)
    ]}


def capture(args, folder, spec):
    reference, source_provenance, opening, panel = frozen_boundary(spec)
    source, destination = folder / 'source', folder / '800'
    source.mkdir()
    destination.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original production-caption pilot requires the frozen OCR model and version')
        saved, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        for metadata in (source_metadata, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Original production-caption pilot differs from the frozen runtime or assets')
        if (count, len(prefix)) != (source_provenance['launch_checkpoints'], source_provenance['save_checkpoints']):
            raise ProtocolError('Original production-caption pilot differs from the frozen save prefix')
        digest = sha256(saved.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing production-caption pilot save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(saved, copied)
        preferences.compact.context.load_map(driver, ocr, destination)
        memory = CAMERA.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        cities = opening['paint']['cities']
        regions = caption_regions(cities)
        baseline = None

        def observe(image, step, click):
            world = CLASSIC.saved.scenario.state(driver)
            if canonical(world) != canonical(opening['world']):
                raise ProtocolError('Original production-caption pilot changed a guarded scenario field')
            camera = CAMERA.read_camera(memory)
            if camera != opening['camera']:
                raise VisionError('Original production-caption pilot camera differs from the frozen camera')
            if 'checked' in step:
                paint = read_panel(image, ocr, step['checked'], panel['paint'])
            else:
                if baseline is None and preferences.map_paint(image, ocr, world, True)['cities'] != cities:
                    raise VisionError('Original opening captions differ from the frozen text or bounds')
                paint = read_map(image, ocr, regions, baseline)
            point = {'id': step['id'], 'world': world, 'camera': camera, 'paint': paint}
            if click is not None:
                point['input_viewport_point'] = click
            return point

        trace = []
        for step in spec['steps']:
            click = preferences.perform(driver, step, trace[-1] if trace else None)
            frame = destination / f'{step["id"]}.png'
            trace.append(CLASSIC.settling.settle(driver, ocr, frame, lambda image: observe(image, step, click)))
            if step['id'] == 'map-before':
                with ocr.Image.open(frame) as accepted:
                    image = accepted.convert('RGB')
                    baseline = [caption_mask(image, region['sample_bounds']) for region in regions]
        if any(sha256(path.read_bytes()).digest() != digest for path in (saved, copied)):
            raise ProtocolError('Original production-caption pilot changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source_provenance, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic production-caption pilot')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-production-captions-', dir=args.artifacts))
    before = fingerprint()
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original compact production captions recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
