#!/usr/bin/env python3
"""Measure Classic compact toolbar tooltip paint through pointer-only inputs."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_map_toolbar_pilot_original as toolbar
from ui import workshop_tooltips_original as tips
from ui.vision import VisionError


CLASSIC = toolbar.CLASSIC
CAMERA = toolbar.CAMERA
UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-map-toolbar-hover-pilot.json'
CLICK_ARCHIVE = UI / 'observations/smac-gog-classic-compact-map-toolbar.json'
# Includes the frozen compact Alien Crossfire toolbar tooltip region and nearby
# paint. A recognized Classic frame must overlap it, whatever the caption.
TOOLTIP_SEARCH = (556, 500, 800, 600)


def fingerprint():
    digest = sha256(toolbar.fingerprint().encode())
    for path in (Path(__file__), CASES, CLICK_ARCHIVE, Path(tips.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def move_verified(driver, point):
    tips.move(driver, point)
    if tips.input_position(driver) != point:
        raise ProtocolError('Original Classic toolbar pointer did not reach the requested position')


def move_over(driver, baseline, accepted, control):
    paint = toolbar.toolbar_paint(baseline)
    if paint != accepted['opening']['toolbar_glyph_bounds']:
        raise ProtocolError('Original Classic toolbar hover opening glyphs differ from frozen click evidence')
    event = accepted['input']
    bounds = paint[control]
    x, y = event['point']
    left, top, right, bottom = bounds
    if (event['control'] != control or event['painted_bounds'] != bounds
            or not (left <= x < right and top <= y < bottom)):
        raise ProtocolError('Frozen Classic toolbar point does not hit its live painted bounds')
    move_verified(driver, event['point'])
    return {'kind': 'pointer-move', 'control': control, 'point': event['point'], 'painted_bounds': bounds}


def candidates(image, baseline):
    return [frame for frame in tips.tooltip_frames(image, baseline) if tips.overlaps(frame, TOOLTIP_SEARCH)]


def describe(image, ocr, frame, control):
    try:
        root, *glyphs = tips.tooltip_elements(image, ocr, frame, {}, control)
    except VisionError:
        left, top, right, bottom = frame
        glyph_bounds = toolbar.palette_bounds(image, (left + 1, top + 1, right - 1, bottom - 1), {tips.WHITE})
        return {'bounds': list(frame), 'text_status': 'unresolved', 'label': None,
                'glyph_bounds': [glyph_bounds] if glyph_bounds else []}
    return {'bounds': root['bounds'], 'text_status': 'ocr-consensus', 'label': root['label'],
            'glyph_bounds': [glyph['bounds'] for glyph in glyphs]}


def summarize(samples, baseline, ocr, control, old_tooltip=None):
    """Classify the terminal pair and retain a bounded no-observation path."""
    before, last = samples[-2:]
    earlier_image, earlier_frames = before
    image, frames = last
    if len(frames) == 1 and earlier_frames == frames:
        frame, = frames
        if earlier_image.crop(frame).tobytes() == image.crop(frame).tobytes():
            present = describe(image, ocr, frame, control)
            status = 'stable-frame-observed'
            if old_tooltip and present['bounds'] == old_tooltip['bounds']:
                status = 'frame-remains-at-hover-bounds'
            return {'status': status, 'tooltip': present}
    if old_tooltip and not frames and not earlier_frames:
        box = old_tooltip['bounds']
        restored = baseline.crop(box).tobytes()
        if all(sample.crop(box).tobytes() == restored for sample in (earlier_image, image)):
            return {'status': 'hover-frame-cleared-and-paint-restored', 'tooltip': None}
        return {'status': 'no-supported-frame-at-departure-paint-unresolved', 'tooltip': None}
    if not any(frame_list for _, frame_list in samples):
        return {'status': 'no-supported-frame-observed', 'tooltip': None}
    return {'status': 'transient-or-ambiguous-frame-observations', 'tooltip': None}


def sample_stage(driver, ocr, directory, stage, plan, pointer, baseline, read_state, control,
                 old_tooltip=None):
    time.sleep(plan['initial_wait_ms'] / 1000)
    history = []
    private_measurements = []
    for index in range(plan['count']):
        if tips.input_position(driver) != pointer:
            raise ProtocolError('Original Classic toolbar pointer moved during sampling')
        frame = directory / f'{stage}-{index}.png'
        driver.snapshot(frame)
        with ocr.Image.open(frame) as source:
            image = source.convert('RGB')
        if image.size != baseline.size:
            raise ProtocolError('Original Classic toolbar viewport changed during hover')
        state = read_state()
        frames = candidates(image, baseline)
        history.append((image, frames))
        private_measurements.append({'candidate_frames': frames, 'native': state})
        if index + 1 < plan['count']:
            time.sleep(plan['between_samples_ms'] / 1000)
    if tips.input_position(driver) != pointer:
        raise ProtocolError('Original Classic toolbar pointer moved after sampling')
    (directory / f'{stage}-measurements.json').write_text(canonical(private_measurements) + '\n')
    return {**summarize(history, baseline, ocr, control, old_tooltip), 'native': state,
            'verified_pointer': pointer}


def capture(args, folder, spec):
    accepted, = validate_observations(read_json(CLICK_ARCHIVE), read_json(toolbar.CASES)).values()
    source = folder / 'source'
    source.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        source_file, source_trace, launches, source_meta = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        provenance = {'case': spec['source_case'], 'launch_checkpoints': launches,
                      'save_checkpoints': len(source_trace),
                      'executable_sha256': source_meta['executable_sha256'], 'bytes_preserved': True}
        if provenance != accepted['source']:
            raise ProtocolError('Original Classic toolbar hover source provenance differs')
        source_digest = sha256(source_file.read_bytes()).digest()
        branches = {}
        metadata = None
        for control in spec['controls']:
            prior = accepted['branches'][control]
            expected = prior['opening']
            if canonical(source_trace[-1]['world']) != canonical(expected['world']):
                raise ProtocolError('Original Classic toolbar hover source world differs')
            directory = folder / control
            directory.mkdir()
            with ExitStack() as branch_cleanup:
                driver = CLASSIC.viewport.classic_800(args.assets, args.wine, directory)
                branch_cleanup.callback(driver.close)
                branch_metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
                if (branch_metadata['executable_sha256'] != provenance['executable_sha256']
                        or (metadata is not None and metadata != branch_metadata)):
                    raise ProtocolError('Original Classic toolbar hover executable or runtime metadata differs')
                metadata = branch_metadata
                copied = driver.executable.parent / 'saves' / CLASSIC.FILE
                if copied.exists():
                    raise ProtocolError('Unexpected existing original Classic toolbar hover fixture')
                copied.parent.mkdir(exist_ok=True)
                shutil.copyfile(source_file, copied)
                CAMERA.context.load_map(driver, ocr, directory)
                memory = CAMERA.native.ClassicMemory(driver)
                branch_cleanup.callback(memory.close)
                terrain = toolbar.minimap.landmark.terrain(driver)
                terrain_hash = sha256(canonical(sorted(terrain.items())).encode()).hexdigest()
                if len(terrain) != expected['terrain_cell_count'] or terrain_hash != expected['terrain_sha256']:
                    raise ProtocolError('Original Classic toolbar hover terrain differs from frozen opening')

                def read_state():
                    world = CLASSIC.saved.scenario.state(driver)
                    camera = CAMERA.read_camera(memory)
                    if canonical(world) != canonical(expected['world']) or camera != expected['camera']:
                        raise ProtocolError('Original Classic toolbar hover changed guarded native camera or world')
                    if toolbar.minimap.landmark.terrain(driver) != terrain:
                        raise ProtocolError('Original Classic toolbar hover changed native terrain')
                    if any(sha256(path.read_bytes()).digest() != source_digest for path in (source_file, copied)):
                        raise ProtocolError('Original Classic toolbar hover changed fixture save bytes')
                    return {'camera': camera, 'world': world, 'terrain_cell_count': len(terrain),
                            'terrain_sha256': terrain_hash, 'fixture_bytes_preserved': True}

                def read_opening(image):
                    state = read_state()
                    if CLASSIC.read_hud(image, ocr, False, False) != expected['paint']:
                        raise VisionError('Original Classic toolbar hover opening differs from the frozen map')
                    return {**state, 'toolbar_glyph_bounds': toolbar.toolbar_paint(image)}

                neutral = spec['neutral_pointer']
                move_verified(driver, neutral)
                initial = directory / 'opening.png'
                opening = CLASSIC.settling.settle(driver, ocr, initial, read_opening)
                with ocr.Image.open(initial) as source_image:
                    baseline = source_image.convert('RGB')
                over = move_over(driver, baseline, prior, control)
                hover = sample_stage(driver, ocr, directory, 'hover', spec['samples'], over['point'],
                                     baseline, read_state, control)
                move_verified(driver, neutral)
                departure = sample_stage(driver, ocr, directory, 'departure', spec['samples'], neutral,
                                         baseline, read_state, control, hover['tooltip'])
                branches[control] = {'opening': opening, 'hover_input': over, 'hover': hover,
                                     'departure_input': {'kind': 'pointer-move', 'point': neutral},
                                     'departure': departure}
    return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                      'source': provenance, 'sample_plan': spec['samples'], 'branches': branches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic toolbar hover pilot')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-map-toolbar-hover-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
