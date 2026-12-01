#!/usr/bin/env python3
"""Observe original insufficient reserves and same-year Social Engineering refund."""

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
from ui import crossfire_paid_upheaval_original as paid
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'crossfire-upheaval-limits.json'
PAID_RECORD = Path(__file__).with_name('observations') / 'smacx-gog-2.0-crossfire-paid-upheaval.json'
PAID_CASE = 'gaian-transcend-police-state-upheaval-paid'
REFUND_INK = {(71, 144, 161)}
REFUND_AREA = (507, 621, 686, 644)
REFUND_LABEL = 'UPHEAVAL REFUND: +40 CREDITS'
BONUS = b', ENERGY, 100'


def fingerprint():
    digest = sha256(paid.fingerprint().encode())
    for path in (Path(__file__), CASES, PAID_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare_game(driver, args, funded):
    sources = paid.social.prepare_game(driver, 'doctrine-loyalty')
    if funded:
        return sources
    installed, = (path for path in (driver.work / 'game').iterdir()
                  if path.is_file() and path.name.lower() == 'gaians.txt')
    original, = (path for path in args.assets.iterdir() if path.is_file() and path.name.lower() == 'gaians.txt')
    stock = original.read_bytes()
    edited = paid.social.technology_override(stock, 'GAIANS', 'Ecology', 'DocLoy')
    prepared = installed.read_bytes()
    if (sha256(stock).hexdigest() != sources['gaian_original_sha256']
            or prepared.count(BONUS) != 1 or prepared.replace(BONUS, b'') != edited):
        raise ProtocolError('Original unfunded copy differs from the declared one-tech fixture')
    installed.write_bytes(edited)
    return {**sources, 'gaian_fixture_sha256': sha256(edited).hexdigest()}


def paint_refusal(image, ocr):
    elements = [
        paid.area_element(image, 'refusal', 'dialog', 'Psych Chaplain', (166, 278, 859, 490),
                          paid.FRAME, 'painted-frame'),
        paid.area_element(image, 'refusal-caption', 'panel', 'Caption', (176, 287, 848, 317),
                          paid.INSET, 'painted-frame', 'refusal'),
        paid.area_element(image, 'refusal-body', 'panel', 'Insufficient reserves', (380, 316, 850, 370),
                          paid.INSET, 'painted-frame', 'refusal'),
        paid.area_element(image, 'refusal-graphic', 'graphic', 'Downward graph', (177, 318, 379, 441),
                          {(136, 12, 12), (176, 20, 20), (212, 24, 24)}, 'painted-color-pixels', 'refusal'),
        paid.glyph(image, ocr, 'refusal-heading', (434, 293, 595, 314), paid.BLUE, 'PSYCH CHAPLAIN', 'refusal-caption'),
        paid.glyph(image, ocr, 'refusal-line-one', (385, 321, 841, 341), paid.BLUE,
                   'SUCH A DRASTIC CHANGE IN OUR SOCIETY WOULD COST US 40 ENERGY', 'refusal-body'),
        paid.glyph(image, ocr, 'refusal-line-two', (385, 341, 841, 362), paid.BLUE,
                   'CREDITS TO EFFECT, BUT WE HAVE ONLY 11 CREDITS IN RESERVE.', 'refusal-body'),
        paid.area_element(image, 'refusal-ok', 'button', 'OK', (181, 451, 841, 477),
                          paid.spatial.CONTROL_FILL, 'painted-control', 'refusal'),
        paid.glyph(image, ocr, 'refusal-ok-label', (492, 455, 530, 474), paid.BLACK, 'OK', 'refusal-ok'),
        paid.cost_line(image, ocr, paid.QUOTE),
    ]
    if sum(pixel in paid.spatial.CONTROL_FILL for pixel in image.crop((181, 373, 841, 448)).getdata()) > 100:
        raise VisionError('Original refusal shows an unexpected reply control')
    return {'quoted_cost': 40, 'available_reserves': 11, 'elements': elements}


def paint_refund(image, vision, state, refunded_draft):
    policy = paid.paint_policy(image, vision, state, 0)
    if refunded_draft:
        policy['elements'].append(paid.glyph(image, vision.vision, 'refund', REFUND_AREA, REFUND_INK,
                                            REFUND_LABEL, 'info'))
    elif REFUND_INK & set(image.crop(REFUND_AREA).getdata()):
        raise VisionError('Original pending or refunded panel still paints a refund offer')
    return {**policy, 'quoted_refund': 40 if refunded_draft else None}


def snapshot_extra(driver, vision, frame, view, expected):
    detail, previous = None, None
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        visible, draft, factions = paid.social.read_social(driver)
        if visible:
            state = {'world': paid.original.native(driver), 'difficulty': paid.difficulty.difficulty_code(driver),
                     'factions': factions, 'draft': draft, 'view': view}
            try:
                with vision.Image.open(frame) as source:
                    image = source.convert('RGB')
                if image.size != paid.SIZE:
                    raise ProtocolError('Original upheaval exception viewport differs')
                paint = paint_refusal(image, vision.vision) if view == 'refusal' else paint_refund(image, vision, state, expected)
                point = {'id': frame.stem, 'state': state, 'native_social': paid.tree.read_trees(driver), 'paint': paint}
                if point == previous:
                    return point
                previous = point
            except VisionError as fault:
                detail, previous = str(fault), None
        else:
            previous = None
        time.sleep(.25)
    raise VisionError(f'Original upheaval frame {frame.stem} did not settle: {detail}')


def validate_trace(points, funded, frozen):
    by_id = {point['id']: point for point in points}
    first = points[0]['state']
    previous = frozen[0]['state']
    if funded:
        if points[:6] != frozen[:6]:
            raise ProtocolError('Original refund failed to repeat the complete frozen paid prefix')
    else:
        expected = deepcopy(previous)
        expected['factions']['1']['energy'] -= 100
        if first != expected:
            raise ProtocolError('Original unfunded fixture diverges outside its declared initial reserves')
    for point in points:
        state = point['state']
        if state['world'] != previous['world'] or state['difficulty'] != previous['difficulty']:
            raise ProtocolError(f'Original same-year route changed the guarded world at {point["id"]}')
        if any(state['factions'][owner] != previous['factions'][owner] for owner in ('2', '3', '4', '5', '6', '7')):
            raise ProtocolError(f'Original same-year route changed a rival faction at {point["id"]}')
    if funded:
        pending = frozen[5]['state']['factions']
        for phase in ('pending-reopened', 'reversal-draft', 'reversal-cancelled', 'pending-reopened-again',
                      'reversal-draft-again'):
            if by_id[phase]['state']['factions'] != pending:
                raise ProtocolError(f'Original draft or cancellation changed the paid model at {phase}')
        for phase in ('refunded-map', 'refunded-reopened'):
            if by_id[phase]['state']['factions'] != previous['factions']:
                raise ProtocolError(f'Original confirmed refund did not restore the starting account at {phase}')
    elif any(point['state']['factions'] != first['factions'] for point in points):
        raise ProtocolError('Original refused payment changed an account or committed policy')
    for point in points:
        draft = point['state']['draft']
        if draft is None:
            continue
        proposed = int(point['id'] in ('police-draft', 'quote-default', 'quote-pay-selected', 'insufficient-reserves',
                                        'refusal-dismissed', 'pending-reopened', 'pending-reopened-again'))
        ratings = paid.POLICE_STATE if proposed else paid.SOCIETY
        if draft != {'models': [proposed, 0, 0, 0], 'ratings': ratings}:
            raise ProtocolError(f'Original draft does not match the observed control at {point["id"]}')


def capture(case, args, folder, frozen):
    fixture = case['input']
    funded = fixture['funding_bonus'] == 100
    with ExitStack() as cleanup:
        observer = paid.original.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = paid.original.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        driver = paid.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        sources = prepare_game(driver, args, funded)
        paid.difficulty.setup(driver, observer, vision, folder, fixture)
        points = []

        def observe(identity, view='map', expected=None):
            frame = folder / f'{identity}.png'
            if view in ('refusal', 'refund'):
                result = snapshot_extra(driver, vision, frame, view, expected)
            else:
                result = paid.snapshot(driver, vision, frame, view, expected)
            points.append(result)
            (folder / 'limits-progress.json').write_text(json.dumps(points, indent=2) + '\n')

        def open_policy(identity, view='policy'):
            paid.original.base.raw_key(driver, 'e')
            observe(identity, view, 0)

        def click(identity):
            paid.controls(driver, points[-1], identity)

        observe('initial-map')
        open_policy('opened')
        click('police-state')
        observe('police-draft', 'policy', paid.QUOTE)
        click('ok')
        if funded:
            observe('quote-default', 'quote', 0)
            click('pay')
            observe('quote-pay-selected', 'quote', 1)
            click('quote-ok')
            observe('paid-map')
            open_policy('pending-reopened', 'refund')
            click('frontier')
            observe('reversal-draft', 'refund', True)
            click('cancel')
            observe('reversal-cancelled')
            open_policy('pending-reopened-again', 'refund')
            click('frontier')
            observe('reversal-draft-again', 'refund', True)
            click('ok')
            observe('refunded-map')
            open_policy('refunded-reopened', 'refund')
        else:
            observe('insufficient-reserves', 'refusal')
            click('refusal-ok')
            observe('refusal-dismissed', 'policy', paid.QUOTE)
            click('cancel')
            observe('cancelled-map')
            open_policy('reopened')
        if [point['id'] for point in points] != fixture['checkpoints']:
            raise ProtocolError('Original upheaval routes differ from declared checkpoints')
        validate_trace(points, funded, frozen)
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
        raise ProtocolError('Undeclared original Transcend funding and refund inputs')
    previous = read_json(PAID_RECORD)
    frozen = validate_observations(previous, read_json(paid.CASES))[PAID_CASE]['trace']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Social Engineering capture: {root}', file=sys.stderr, flush=True)
    results, runtime, provenance = [], None, {}
    for case in request['cases']:
        folder = root / case['id']
        folder.mkdir(mode=0o700)
        metadata, sources, output = capture(case, args, folder, frozen)
        if runtime is not None and runtime != metadata:
            raise ProtocolError('Original upheaval runtime changed across cases')
        runtime = metadata
        provenance[case['id']] = sources
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if (fingerprint() != digest or runtime['executable_sha256'] != previous['reference']['executable_sha256']
            or provenance[results[1]['id']] != previous['reference']['sources']):
        raise ProtocolError('Original upheaval source, executable or funded fixture changed')
    write_response(dict(runtime, contract=request['cases'][0]['algorithm'], adapter_sha256=digest, sources=provenance,
                        paid_reference_sha256=sha256(PAID_RECORD.read_bytes()).hexdigest()), results)


if __name__ == '__main__':
    main()
