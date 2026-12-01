#!/usr/bin/env python3
"""Capture the original 39/40-credit Social Engineering payment boundary."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_upheaval_limits_original as limits
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'crossfire-upheaval-threshold.json'
DECLINED_CASE = 'gaian-transcend-police-state-upheaval-declined'
paid = limits.paid


def fingerprint():
    digest = sha256(limits.fingerprint().encode())
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare_game(driver, args, fixture):
    sources = limits.prepare_game(driver, args, funded=False)
    installed, = (path for path in (driver.work / 'game').iterdir()
                  if path.is_file() and path.name.lower() == 'gaians.txt')
    raw = installed.read_bytes()
    records = raw.splitlines(keepends=True)
    index, = (i + 2 for i, line in enumerate(records) if line.strip() == b'#GAIANS')
    bonus_line = records[index].rstrip(b'\r\n')
    if (b'ENERGY' in bonus_line or b';' in bonus_line or bonus_line.count(b',') != 11
            or sha256(raw).hexdigest() != sources['gaian_fixture_sha256']):
        raise ProtocolError('Original funding input expected the verified one-technology source')
    addition = f', ENERGY, {fixture["funding_bonus"]}'.encode()
    records[index] = bonus_line + addition + records[index][len(bonus_line):]
    changed = b''.join(records)
    installed.write_bytes(changed)
    return {**sources, 'gaian_fixture_sha256': sha256(changed).hexdigest()}


def paint_notice(image, ocr, reserves, selected):
    refusal = selected is None
    identity = 'refusal' if refusal else 'quote'
    y = 24 if refusal else 0
    ink = paid.BLUE
    line = (f'CREDITS TO EFFECT, BUT WE HAVE ONLY {reserves} CREDITS IN RESERVE.' if refusal else
            f'CREDITS TO EFFECT. WE HAVE {reserves} CREDITS AVAILABLE.')
    statement = 'WOULD' if refusal else 'WILL'
    top = 451 if refusal else 477
    first_line = (385, 321, 841, 341) if refusal else (385, 297, 843, 318)
    second_line = (385, 341, 841, 362) if refusal else (385, 318, 843, 337)
    elements = [
        paid.area_element(image, identity, 'dialog', 'Psych Chaplain', (166, 255 + y, 859, 490 if refusal else 512),
                          paid.FRAME, 'painted-frame'),
        paid.area_element(image, f'{identity}-caption', 'panel', 'Caption', (176, 264 + y, 848, 292 + y),
                          paid.INSET, 'painted-frame', identity),
        paid.area_element(image, f'{identity}-body', 'panel', 'Upheaval message', (380, 291 + y, 850, 345 + y),
                          paid.INSET, 'painted-frame', identity),
        paid.glyph(image, ocr, f'{identity}-heading', (434, 268 + y, 596, 290 + y), ink, 'PSYCH CHAPLAIN',
                   f'{identity}-caption'),
        paid.glyph(image, ocr, f'{identity}-line-one', first_line, ink,
                   f'SUCH A DRASTIC CHANGE IN OUR SOCIETY {statement} COST US 40 ENERGY', f'{identity}-body'),
        paid.glyph(image, ocr, f'{identity}-line-two', second_line, ink, line, f'{identity}-body'),
        paid.area_element(image, f'{identity}-ok', 'button', 'OK', (181, top, 841, top + 26),
                          paid.spatial.CONTROL_FILL, 'painted-control', identity),
        paid.glyph(image, ocr, f'{identity}-ok-label', (492, top + 3, 530, top + 23), paid.BLACK, 'OK', f'{identity}-ok'),
        paid.cost_line(image, ocr, paid.QUOTE),
    ]
    if refusal:
        elements.append(paid.area_element(image, 'warning-graphic', 'graphic', 'Downward graph', (177, 318, 379, 441),
                                          {(136, 12, 12), (176, 20, 20), (212, 24, 24)}, 'painted-color-pixels', identity))
        if sum(pixel in paid.spatial.CONTROL_FILL for pixel in image.crop((181, 373, 841, 448)).getdata()) > 100:
            raise VisionError('Original refusal shows an unexpected reply control')
    else:
        elements.append(paid.area_element(image, 'portrait', 'graphic', 'Psych Chaplain portrait', (178, 293, 379, 416),
                                          {(80, 104, 104), (116, 144, 144), (193, 128, 84)},
                                          'painted-color-pixels', identity))
        for index, (option, label, top) in enumerate((('never-mind', 'NEVER MIND.', 426),
                                                      ('pay', 'PAY 40 ENERGY CREDITS.', 448))):
            active = image.getpixel((600, top + 5)) in paid.tree.SELECTED_PALETTE
            if active != (index == selected):
                raise VisionError(f'Original exact-reserve quote focus differs at {option}')
            elements.extend((paid.area_element(image, option, 'option', label, (181, top, 840, top + 21),
                                               paid.spatial.CONTROL_FILL, 'painted-control', identity, selected=active),
                             paid.glyph(image, ocr, f'{option}-label', (185, top + 2, 361, top + 19), paid.BLACK,
                                        label, option)))
    return {'quoted_cost': 40, 'available_reserves': reserves, 'selected': selected, 'elements': elements}


def snapshot_notice(driver, vision, frame, selected, credits):
    last, previous = None, None
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        visible, draft, factions = paid.social.read_social(driver)
        if visible:
            state = {'world': paid.original.native(driver), 'difficulty': paid.difficulty.difficulty_code(driver),
                     'factions': factions, 'draft': draft, 'view': 'refusal' if selected is None else 'quote'}
            try:
                with vision.Image.open(frame) as source:
                    image = source.convert('RGB')
                if image.size != paid.SIZE:
                    raise ProtocolError('Original upheaval threshold viewport differs')
                paint = paint_notice(image, vision.vision, credits, selected)
                point = {'id': frame.stem, 'state': state, 'native_social': paid.tree.read_trees(driver), 'paint': paint}
                if point == previous:
                    return point
                previous = point
            except VisionError as fault:
                last, previous = str(fault), None
        else:
            previous = None
        time.sleep(.25)
    raise VisionError(f'Original upheaval threshold frame {frame.stem} did not settle: {last}')


def validate_trace(points, frozen, starting):
    for observed, reference in zip(points, frozen, strict=True):
        expected = deepcopy(reference['state'])
        expected['factions']['1']['energy'] += starting - 111
        if observed['id'] == 'warning':
            expected['view'] = 'refusal'
        if observed['state'] != expected:
            raise ProtocolError(f'Original threshold diverges from guarded all-faction world or charge at {observed["id"]}')


def capture(case, args, folder, frozen):
    fixture = case['input']
    reserves = fixture['starting_reserves']
    with ExitStack() as cleanup:
        observer = paid.original.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = paid.original.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        driver = paid.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        sources = prepare_game(driver, args, fixture)
        paid.difficulty.setup(driver, observer, vision, folder, fixture)
        points = []

        def observe(identity, view='map', expected=None):
            frame = folder / f'{identity}.png'
            if view == 'notice':
                result = snapshot_notice(driver, vision, frame, expected, reserves)
            else:
                result = paid.snapshot(driver, vision, frame, view, expected)
            points.append(result)
            (folder / 'threshold-progress.json').write_text(json.dumps(points, indent=2) + '\n')

        def open_policy(identity):
            paid.original.base.raw_key(driver, 'e')
            observe(identity, 'policy', 0)

        def click(control):
            paid.controls(driver, points[-1], control)

        observe('initial-map')
        open_policy('opened')
        click('police-state')
        observe('police-draft', 'policy', paid.QUOTE)
        click('ok')
        if reserves == 40:
            observe('quote-default', 'notice', 0)
            click('pay')
            observe('quote-pay-selected', 'notice', 1)
            click('quote-ok')
            observe('paid-map')
        else:
            observe('warning', 'notice')
            click('refusal-ok')
            observe('warning-dismissed', 'policy', paid.QUOTE)
            click('cancel')
            observe('cancelled-map')
        paid.original.timing.hold_units(driver)
        paid.opening.wait_turn_complete(driver, vision, folder / 'turn-complete.png')
        observe('held')
        paid.opening.next_turn(driver, vision, folder, 'ordinary-turn', 2)
        observe('new-year')
        open_policy('reopened')
        if [point['id'] for point in points] != fixture['checkpoints']:
            raise ProtocolError('Original threshold steps differ from the declared recording')
        validate_trace(points, frozen, reserves)
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, sources, {'space': paid.spatial.VIEWPORT_SPACE, 'size': list(paid.SIZE), 'trace': points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Transcend funding threshold')
    original = read_json(limits.PAID_RECORD)
    previous = validate_observations(original, read_json(paid.CASES))
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Social Engineering threshold capture: {root}', file=sys.stderr, flush=True)
    runtime, results, provenance = None, [], {}
    for case, control in zip(request['cases'], (DECLINED_CASE, limits.PAID_CASE), strict=True):
        folder = root / case['id']
        folder.mkdir(mode=0o700)
        metadata, sources, output = capture(case, args, folder, previous[control]['trace'])
        if runtime is not None and runtime != metadata:
            raise ProtocolError('Original threshold runtime changed across cases')
        runtime = metadata
        provenance[case['id']] = sources
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if fingerprint() != digest or runtime['executable_sha256'] != original['reference']['executable_sha256']:
        raise ProtocolError('Original threshold source or executable changed')
    write_response(dict(runtime, contract=request['cases'][0]['algorithm'], adapter_sha256=digest, sources=provenance,
                        paid_reference_sha256=sha256(limits.PAID_RECORD.read_bytes()).hexdigest()), results)


if __name__ == '__main__':
    main()
