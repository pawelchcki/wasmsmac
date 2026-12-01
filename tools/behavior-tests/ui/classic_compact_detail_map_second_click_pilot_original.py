#!/usr/bin/env python3
"""Test a second original Detail Map click with a retained tooltip allowed."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_detail_map_round_trip_pilot_original as v1
from ui.vision import VisionError


CLASSIC, CAMERA, toolbar, hover = v1.CLASSIC, v1.CAMERA, v1.toolbar, v1.hover
CONTROL, CROPS = v1.CONTROL, v1.CROPS
UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-detail-map-second-click-pilot.json'
HISTORY = UI / 'observations/smac-gog-classic-compact-detail-map-round-trip.json'


def fingerprint():
    digest = sha256(v1.fingerprint().encode())
    for path in (Path(__file__), CASES, HISTORY):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def second_target(samples, expected_glyphs, point):
    """Require stable accepted paint and reject a frame covering the click."""
    previous, current = samples[-2:]
    if previous['toolbar_glyph_bounds'] != current['toolbar_glyph_bounds']:
        return None, 'second-target-paint-unstable'
    bounds = v1.live_target_bounds(current['toolbar_glyph_bounds'], expected_glyphs, point)
    if bounds is None:
        return None, 'second-target-paint-unavailable'
    x, y = point
    if any(left <= x < right and top <= y < bottom
           for sample in (previous, current) for left, top, right, bottom in sample['frames']):
        return None, 'second-target-tooltip-obstructed'
    return {'kind': 'left-click', 'control': CONTROL, 'point': point, 'painted_bounds': bounds}, None


def capture(args, folder, spec):
    history, = validate_observations(read_json(HISTORY), read_json(v1.CASES)).values()
    click_receipt, = validate_observations(read_json(hover.CLICK_ARCHIVE), read_json(toolbar.CASES)).values()
    prior = click_receipt['branches'][CONTROL]
    expected = prior['opening']
    first_departure = history['stages'][-1]
    if (click_receipt['source'] != history['source']
            or first_departure['stage'] != 'after-first-click-and-departure'
            or first_departure['inputs'][0] != prior['input']):
        raise ProtocolError('Frozen Detail Map click and departure sources disagree')
    expected_second_glyphs = first_departure['toolbar_glyph_bounds']
    source, directory = folder / 'source', folder / 'compact'
    source.mkdir()
    directory.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        saved, trace, launches, source_meta = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        provenance = {'case': spec['source_case'], 'launch_checkpoints': launches,
                      'save_checkpoints': len(trace), 'executable_sha256': source_meta['executable_sha256'],
                      'bytes_preserved': True}
        if provenance != click_receipt['source'] or canonical(trace[-1]['world']) != canonical(expected['world']):
            raise ProtocolError('Original Detail Map generated fixture differs from frozen opening')
        save_digest = sha256(saved.read_bytes()).digest()
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if driver.metadata['executable_sha256'] != provenance['executable_sha256']:
            raise ProtocolError('Original Detail Map compact executable differs from frozen opening')
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original Detail Map fixture')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(saved, copied)
        CAMERA.context.load_map(driver, ocr, directory)
        memory = CAMERA.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        terrain = toolbar.minimap.landmark.terrain(driver)
        terrain_hash = sha256(canonical(sorted(terrain.items())).encode()).hexdigest()
        if len(terrain) != expected['terrain_cell_count'] or terrain_hash != expected['terrain_sha256']:
            raise ProtocolError('Original Detail Map terrain differs from frozen opening')

        def state():
            native = {'camera': CAMERA.read_camera(memory), 'world': CLASSIC.saved.scenario.state(driver),
                      'terrain_cell_count': len(terrain), 'terrain_sha256': terrain_hash,
                      'fixture_bytes_preserved': True}
            if canonical(native) != canonical({key: expected[key] for key in native}):
                raise ProtocolError('Original Detail Map action changed the guarded camera or world')
            if toolbar.minimap.landmark.terrain(driver) != terrain:
                raise ProtocolError('Original Detail Map action changed native terrain')
            if any(sha256(path.read_bytes()).digest() != save_digest for path in (saved, copied)):
                raise ProtocolError('Original Detail Map action changed fixture save bytes')
            return native

        def read_opening(image):
            result = state()
            if CLASSIC.read_hud(image, ocr, False, False) != expected['paint']:
                raise VisionError('Original Detail Map HUD differs from frozen opening')
            return result

        neutral, plan = spec['neutral_pointer'], spec['samples']
        hover.move_verified(driver, neutral)
        path = directory / 'opening.png'
        initial = CLASSIC.settling.settle(driver, ocr, path, read_opening)
        with ocr.Image.open(path) as image:
            opening = image.convert('RGB')
        opening_bytes = v1.content_bytes(opening)
        first = toolbar.measured_click(opening, toolbar.toolbar_paint(opening),
                                       expected['toolbar_glyph_bounds'], CONTROL)
        if first != prior['input']:
            raise ProtocolError('Original Detail Map initial control differs from frozen click')
        events = [{'stage': 'opening', 'input': {'kind': 'pointer-move', 'point': neutral},
                   'native': initial, 'content': v1.content_projection(opening_bytes, opening_bytes, opening_bytes, [])}]

        def save_progress():
            (directory / 'settled-stages.json').write_text(canonical(events) + '\n')

        def observe(stage, point, input_events, content=True):
            history = []
            diagnostics = []
            time.sleep(plan['initial_wait_ms'] / 1000)
            for index in range(plan['count']):
                if hover.tips.input_position(driver) != point:
                    raise ProtocolError('Original Detail Map pointer differs at sample')
                path = directory / f'{stage}-{index}.png'
                driver.snapshot(path)
                with ocr.Image.open(path) as source_image:
                    image = source_image.convert('RGB')
                native = state()
                crops = v1.content_bytes(image)
                candidates = hover.candidates(image, opening)
                history.append((image, candidates))
                diagnostics.append({'frames': candidates, 'native': native,
                                    'toolbar_glyph_bounds': toolbar.toolbar_paint(image),
                                    'crop_sha256': {name: sha256(value).hexdigest() for name, value in crops.items()}})
                if index + 1 < plan['count']:
                    time.sleep(plan['between_samples_ms'] / 1000)
            if hover.tips.input_position(driver) != point:
                raise ProtocolError('Original Detail Map pointer moved after sampling')
            (directory / f'{stage}-measurements.json').write_text(canonical(diagnostics) + '\n')
            sample = {'stage': stage, 'inputs': input_events, 'verified_pointer': point, 'native': native,
                      'tooltip': hover.summarize(history, opening, ocr, CONTROL),
                      'toolbar_glyph_bounds': diagnostics[-1]['toolbar_glyph_bounds']}
            if content:
                preceding, last = history[-2:]
                sample['content'] = v1.content_projection(v1.content_bytes(preceding[0]), crops, opening_bytes,
                                                       [*preceding[1], *last[1]])
                if sample['content']['status'] == 'settled':
                    sample['content']['terrain_palette_bounds'] = {
                        name: toolbar.palette_bounds(image, CROPS['pane'], {color})
                        for name, color in (('land', toolbar.minimap.LAND), ('water', toolbar.minimap.WATER))
                    }
            events.append(sample)
            save_progress()
            return diagnostics[-2:]

        def click_and_depart(event):
            if hover.tips.input_position(driver) != event['point']:
                raise ProtocolError('Original Detail Map pointer does not precede the measured click')
            driver.click(*event['point'])
            hover.move_verified(driver, neutral)
            return [event, {'kind': 'pointer-move', 'point': neutral}]

        save_progress()
        point = first['point']
        hover.move_verified(driver, point)
        events.append({'stage': 'first-target', 'input': {'kind': 'pointer-move', 'point': point}})
        save_progress()
        first_samples = observe('after-first-click-and-departure', neutral, click_and_depart(first))
        witness, stop = second_target(first_samples, expected_second_glyphs, point)
        if witness is not None:
            hover.move_verified(driver, point)
            reentry = observe('second-target', point, [{'kind': 'pointer-move', 'point': point}], content=False)
            witness, stop = second_target(reentry, expected_second_glyphs, point)
            if witness is None:
                hover.move_verified(driver, neutral)
                observe('departure-without-second-click', neutral, [{'kind': 'pointer-move', 'point': neutral}])
            else:
                observe('after-second-click-and-departure', neutral, click_and_depart(witness))
                stop = 'second-click-sampled'

        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    receipts = {'initial_click_archive_sha256': sha256(hover.CLICK_ARCHIVE.read_bytes()).hexdigest(),
                'historical_departure_archive_sha256': sha256(HISTORY.read_bytes()).hexdigest()}
    return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                      'source': provenance, 'control_receipts': receipts,
                      'sample_plan': plan, 'stop': stop, 'stages': events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic Detail Map second-click pilot')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-detail-map-second-click-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
