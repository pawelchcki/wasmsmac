#!/usr/bin/env python3
"""Measure original Classic right-click contexts and the actual compact city transition."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_city_viewport_original as city
from ui import classic_map_viewport_original as classic
from ui import crossfire_map_context_viewport_original as context


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-map-context-viewport.json'


def fingerprint():
    digest = sha256()
    sources = (Path(__file__), CASES, classic.CASES, city.CASES, context.CASES, *(
        Path(module.__file__) for module in (classic, classic.source_save, classic.saved, classic.viewport,
                                           city, context, context.menu)))
    for path in sources:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def perform(driver, step, previous):
    if key := step.get('key'):
        driver.key(key)
        return None
    if named := step.get('button'):
        button, = [item for item in previous['paint']['elements'] if item['id'] == named]
        left, top, right, bottom = button['bounds']
        x, y = step['point']
        if not (left <= x < right and top <= y < bottom):
            raise ProtocolError('Original Classic city input misses the measured button')
        driver.click(x, y)
        return [x, y]
    return context.perform(driver, step, previous)


def observe(driver, image, ocr, step, world, transcripts, input_point):
    live = classic.saved.scenario.state(driver)
    if live != world:
        raise ProtocolError('Original Classic context changed one of the saved scenario fields')
    view = step['view']
    if view == 'context':
        role = step['menu']
        paint = context.context_menu(image, step['left'], role, transcripts[role], None)
    elif view == 'city':
        paint = city.read_city(image, ocr, 'RESOURCE')
    else:
        paint = classic.read_hud(image, ocr, False, False)
    point = {'id': step['id'], 'view': view, 'paint': paint, 'world': live}
    if input_point:
        point['input_viewport_point'] = input_point
    return point


def load_map(driver, ocr, folder):
    classic.viewport.start(driver)
    centers = classic.viewport.classic.MAIN_CENTERS
    classic.viewport.settled(driver, ocr, folder / 'title.png', centers, 'START GAME', 0)
    for _ in range(3):
        driver.key('ArrowDown')
        time.sleep(.15)
    classic.viewport.settled(driver, ocr, folder / 'load-title-focused.png', centers, 'START GAME', 3)
    driver.key('Enter')
    classic.settling.settle(driver, ocr, folder / 'load-file-selected.png',
                            lambda image: classic.read_selector(image, ocr))
    classic.saved.press(driver, ['Enter'], classic.FILE)


def capture(args, folder, spec):
    source, destination = folder / 'source', folder / '800'
    source.mkdir()
    destination.mkdir()
    with ExitStack() as close:
        ocr = classic.controls.vision.MenuVision()
        close.callback(ocr.close)
        source_file, source_trace, count, source_metadata = classic.source_save.source_capture(args, ocr, source, spec)
        original_bytes = sha256(source_file.read_bytes()).digest()
        driver = classic.viewport.classic_800(args.assets, args.wine, destination)
        close.callback(driver.close)
        copy = driver.executable.parent / 'saves' / classic.FILE
        if copy.exists():
            raise ProtocolError('Unexpected existing original Classic save target')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(source_file, copy)
        load_map(driver, ocr, destination)
        world = source_trace[-1]['world']
        trace = []
        for step in spec['steps']:
            input_point = perform(driver, step, trace[-1] if trace else None)
            frame = destination / f'{step["id"]}.png'
            trace.append(classic.settling.settle(driver, ocr, frame, lambda image: observe(
                driver, image, ocr, step, world, spec['transcripts'], input_point)))
        if any(sha256(path.read_bytes()).digest() != original_bytes for path in (source_file, copy)):
            raise ProtocolError('Original Classic context altered its input save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        provenance = {'case': spec['source_case'], 'executable_sha256': source_metadata['executable_sha256'],
                      'launch_checkpoints': count, 'save_checkpoints': len(source_trace), 'bytes_preserved': True}
        return metadata, {'space': classic.controls.spatial.VIEWPORT_SPACE, 'size': list(classic.viewport.SIZE),
                          'source': provenance, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the original Classic compact context case')
    case, = request['cases']
    if case['input']['viewport'] != list(classic.viewport.SIZE):
        raise ProtocolError('Original Classic context requires the declared physical 800×600 viewport')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-map-context-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
