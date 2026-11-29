#!/usr/bin/env python3
"""Measure the visible pointer on each original compact Workshop lesson."""

import argparse
from collections import deque
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_workshop_tour_original as guide


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-workshop-tour-pointers.json'
RECORDED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-tour.json'
SETUP, SMALL = guide.SETUP, guide.SMALL
COLOR, = guide.PAINT.TOUR_POINTER


def line_component(image, background=None):
    colors = image.load()
    behind = background.load() if background else None
    remaining = {(x, y) for y in range(image.height) for x in range(image.width)
                 if colors[x, y] == COLOR and (behind is None or behind[x, y] != COLOR)}
    largest = []
    while remaining:
        first = remaining.pop()
        group = [first]
        pending = deque(group)
        while pending:
            x, y = pending.popleft()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    neighbor = x + dx, y + dy
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        pending.append(neighbor)
                        group.append(neighbor)
        if len(group) > len(largest):
            largest = group
    if not largest:
        return None
    x, y = zip(*largest, strict=True)
    return {'bounds': [min(x), min(y), max(x) + 1, max(y) + 1], 'pixel_count': len(largest)}


def wait_visible(driver, vision, initial, path):
    with vision.Image.open(initial) as raw:
        image = raw.convert('RGB')
    deadline = time.monotonic() + 1.5
    while True:
        line = line_component(image)
        if line and line['pixel_count'] >= 170:
            return image
        if time.monotonic() >= deadline:
            return None
        driver.snapshot(path)
        with vision.Image.open(path) as raw:
            image = raw.convert('RGB')
        time.sleep(.15)


def capture(args, scenario, folder):
    spec = scenario['input']
    with ExitStack() as cleanup:
        env = cleanup.enter_context(guide.prefs.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = env['PULSE_SERVER']
        driver.env['PULSE_SINK'] = guide.prefs.sink.SINK
        vision = guide.prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = guide.prefs.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        baseline = guide.native.map_state(guide.native.read_native(driver))
        samples = {}
        previous = None
        for step in spec['steps']:
            if action := step.get('action'):
                guide.perform(driver, action, previous)
            phase = step['id']
            frame = folder / f'{phase}.png'
            previous = SETUP.settle(driver, vision, frame,
                                    lambda image: guide.read_checkpoint(driver, image, vision, step, baseline))
            if step['view'] in guide.LABELS:
                samples[phase] = wait_visible(driver, vision, frame, folder / f'{phase}-pointer.png')
            if phase == 'tour-complete':
                restored = frame
        with vision.Image.open(restored) as raw:
            background = raw.convert('RGB')
        observations = []
        for phase, image in samples.items():
            pointer = line_component(image, background) if image else None
            if pointer and pointer['pixel_count'] < 170:
                pointer = None
            observations.append({'id': phase, 'pointer': pointer})
        (folder / 'visible-samples.json').write_text(json.dumps(observations, indent=2) + '\n')
        if SMALL.device(driver) != desktop:
            raise ProtocolError('Original Workshop pointer route changed the display')
        metadata = dict(driver.metadata, map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': guide.prefs.spatial.VIEWPORT_SPACE, 'size': list(SETUP.SIZE),
                          'desktop': desktop, 'trace': observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared Workshop pointer observation')
    case, = request['cases']
    source_case, = [scenario for scenario in read_json(guide.CASES)['cases']
                    if scenario['id'] == case['input']['source_case']]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-workshop-pointers-', dir=args.artifacts))
    phases = [step['id'] for step in source_case['input']['steps'] if step['view'] in guide.LABELS]
    pointers = {}
    reference = None
    for attempt in range(case['input']['max_original_sessions']):
        session_path = folder / f'original-{attempt + 1}'
        session_path.mkdir()
        metadata, result = capture(args, source_case, session_path)
        if reference is not None and metadata != reference:
            raise ProtocolError('Original Workshop guide pointer runtime changed between samples')
        reference = metadata
        for item in result['trace']:
            phase, pointer = item['id'], item['pointer']
            if pointer is None:
                continue
            bounds = pointer['bounds']
            if phase in pointers and pointers[phase] != bounds:
                raise ProtocolError(f'Original Workshop painted pointer geometry varied at {phase}')
            pointers[phase] = bounds
        if len(pointers) == len(phases):
            break
    missing = [phase for phase in phases if phase not in pointers]
    if missing:
        raise ProtocolError(f'Original Workshop guide pointer never appeared at {missing!r}')
    result['trace'] = [{'id': phase, 'pointer': {'bounds': pointers[phase]}} for phase in phases]
    files = (Path(__file__), CASES, Path(guide.__file__), guide.CASES, RECORDED)
    digest = sha256(b''.join(path.read_bytes() for path in files)
                    + (guide.prefs.fingerprint() + guide.native.fingerprint()).encode()).hexdigest()
    data = dict(reference, adapter_sha256=digest, contract=case['algorithm'],
                route_reference_sha256=sha256(RECORDED.read_bytes()).hexdigest())
    write_response(data, [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
