#!/usr/bin/env python3
"""Measure the original Detail Map pane after one or two guarded clicks."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_map_toolbar_hover_pilot_original as hover
from ui.vision import VisionError


CLASSIC, CAMERA, toolbar = hover.CLASSIC, hover.CAMERA, hover.toolbar
UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-detail-map-round-trip-pilot.json'
HOVER_ARCHIVE = UI / 'observations/smac-gog-classic-compact-map-toolbar-hover.json'
CONTROL = 'map-display'
# The known toolbar tooltip starts at y544. Keep its band and the toolbar
# out of both content crops. These scopes are observers, not widget bounds.
CROPS = {'pane': (556, 432, 795, 544), 'terrain': toolbar.minimap.TERRAIN_SEARCH}


def fingerprint():
    digest = sha256(hover.fingerprint().encode())
    for path in (Path(__file__), CASES, HOVER_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def content_bytes(image):
    if image.size != (800, 600) or image.mode != 'RGB':
        raise ProtocolError('Detail Map crops require original physical 800×600 RGB paint')
    return {name: image.crop(box).tobytes() for name, box in CROPS.items()}


def content_projection(previous, current, opening, terminal_frames):
    if any(hover.tips.overlaps(frame, box) for frame in terminal_frames for box in CROPS.values()):
        return {'status': 'tooltip-overlaps-content', 'crops': None}
    if previous != current:
        return {'status': 'content-not-settled', 'crops': None}
    return {'status': 'settled', 'crops': {
        name: {'bounds': list(box), 'rgb_sha256': sha256(current[name]).hexdigest(),
               'matches_opening': current[name] == opening[name]}
        for name, box in CROPS.items()
    }}


def live_target_bounds(glyphs, expected_glyphs, point):
    if glyphs != expected_glyphs or glyphs.get(CONTROL) is None:
        return None
    left, top, right, bottom = glyphs[CONTROL]
    x, y = point
    return glyphs[CONTROL] if left <= x < right and top <= y < bottom else None


def second_target(glyphs, expected_glyphs, point, tooltip, expected_tooltip):
    bounds = live_target_bounds(glyphs, expected_glyphs, point)
    if bounds is None or tooltip is None or tooltip != expected_tooltip:
        return None
    return {'kind': 'left-click', 'control': CONTROL, 'point': point,
            'painted_bounds': bounds, 'tooltip_witness': tooltip}


def capture(args, folder, spec):
    click_receipt, = validate_observations(read_json(hover.CLICK_ARCHIVE), read_json(toolbar.CASES)).values()
    hover_receipt, = validate_observations(read_json(HOVER_ARCHIVE), read_json(hover.CASES)).values()
    prior = click_receipt['branches'][CONTROL]
    prior_hover = hover_receipt['branches'][CONTROL]
    expected = prior['opening']
    if (click_receipt['source'] != hover_receipt['source']
            or prior['input']['point'] != prior_hover['hover_input']['point']):
        raise ProtocolError('Frozen Detail Map click and hover sources disagree')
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
        opening_bytes = content_bytes(opening)
        first = toolbar.measured_click(opening, toolbar.toolbar_paint(opening),
                                       expected['toolbar_glyph_bounds'], CONTROL)
        if first != prior['input']:
            raise ProtocolError('Original Detail Map initial control differs from frozen click')
        events = [{'stage': 'opening', 'input': {'kind': 'pointer-move', 'point': neutral},
                   'native': initial, 'content': content_projection(opening_bytes, opening_bytes, opening_bytes, [])}]

        def save_progress():
            (directory / 'settled-stages.json').write_text(canonical(events) + '\n')

        def observe(stage, point, reference, input_events, content=True, shown=None):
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
                crops = content_bytes(image)
                candidates = hover.candidates(image, reference)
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
                      'tooltip': hover.summarize(history, reference, ocr, CONTROL, shown),
                      'toolbar_glyph_bounds': diagnostics[-1]['toolbar_glyph_bounds']}
            if content:
                preceding, last = history[-2:]
                sample['content'] = content_projection(content_bytes(preceding[0]), crops, opening_bytes,
                                                       [*preceding[1], *last[1]])
                if sample['content']['status'] == 'settled':
                    sample['content']['terrain_palette_bounds'] = {
                        name: toolbar.palette_bounds(image, CROPS['pane'], {color})
                        for name, color in (('land', toolbar.minimap.LAND), ('water', toolbar.minimap.WATER))
                    }
            events.append(sample)
            save_progress()
            return sample, image, diagnostics[-2]['toolbar_glyph_bounds']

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
        after_first, first_image, preceding_glyphs = observe(
            'after-first-click-and-departure', neutral, opening, click_and_depart(first))
        stop = 'second-target-paint-unavailable'
        glyphs = after_first['toolbar_glyph_bounds']
        expected_glyphs = prior['after_click']['paint']['toolbar_glyph_bounds']
        expected_tip = prior_hover['hover']['tooltip']
        if (glyphs == preceding_glyphs and after_first['content']['status'] == 'settled'
                and after_first['tooltip']['status'] == 'no-supported-frame-observed'
                and live_target_bounds(glyphs, expected_glyphs, point)):
            hover.move_verified(driver, point)
            reentry, _, before_reentry_glyphs = observe(
                'second-hover', point, first_image, [{'kind': 'pointer-move', 'point': point}], content=False)
            witness = second_target(reentry['toolbar_glyph_bounds'], expected_glyphs, point,
                                    reentry['tooltip']['tooltip'], expected_tip)
            if before_reentry_glyphs != reentry['toolbar_glyph_bounds']:
                witness = None
            if witness is None:
                stop = 'second-hover-unverified'
                hover.move_verified(driver, neutral)
                observe('departure-without-second-click', neutral, first_image,
                        [{'kind': 'pointer-move', 'point': neutral}], shown=reentry['tooltip']['tooltip'])
            else:
                observe('after-second-click-and-departure', neutral, first_image, click_and_depart(witness),
                        shown=witness['tooltip_witness'])
                stop = 'second-click-sampled'

        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    receipts = {'initial_click_archive_sha256': sha256(hover.CLICK_ARCHIVE.read_bytes()).hexdigest(),
                'tooltip_archive_sha256': sha256(HOVER_ARCHIVE.read_bytes()).hexdigest()}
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
        raise ProtocolError('Expected only the declared original Classic Detail Map round-trip pilot')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-detail-map-round-trip-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
