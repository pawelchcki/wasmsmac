#!/usr/bin/env python3
"""Observe an original human Police State upheaval quote, payment and activation."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_difficulty_original as difficulty, ai_opening_original as opening, original
from ui import laboratory_locations_original as lab, map_hud_locations_original as hud
from ui import social_engineering_original as social, social_widget_tree_original as tree, spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'crossfire-paid-upheaval.json'
SIZE = (1024, 768)
BLUE = {(92, 124, 188)}
FRAME = {(49, 78, 44)}
INSET = {(35, 59, 34)}
BLACK = {(0, 0, 0)}
ORANGE = {hud.ORANGE_TEXT}
MAP_TEXT = {hud.TEAL_TEXT}
SOCIETY = [0, 2, 0, 0, -1, -1, 0, 1, 0, 0, 0]
POLICE_STATE = [0, 0, 2, 0, -1, 1, 0, 1, 0, 0, 0]
QUOTE = 40


def fingerprint():
    digest = sha256((tree.fingerprint() + difficulty.fingerprint() + hud.fingerprint()).encode())
    for path in (Path(__file__), CASES, Path(lab.__file__), Path(element.__code__.co_filename)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def bounds(image, area, palette):
    return spatial.measure_bounds(image, area, palette.__contains__)


def glyph(image, ocr, name, area, palette, expected, parent=None, alternate=None):
    actual, measured = lab.text_from_palette(image, ocr, area, palette, (3, 4, 5, 6))
    if actual.replace('’', "'") not in (expected, alternate):
        raise VisionError(f'Original {name} reads {actual!r}, expected {expected!r}')
    return element(name, 'text', expected, measured, 'glyph-pixels', parent)


def area_element(image, name, role, label, area, palette, measurement, parent=None, **extra):
    return element(name, role, label, bounds(image, area, palette), measurement, parent, **extra)


def paint_map(image, ocr, state):
    year = 2100 + state['world']['turn']
    credits = state['factions']['1']['energy']
    elements = [
        glyph(image, ocr, 'capital', (475, 326, 600, 344), {(16, 228, 0)}, "GAIA'S LANDING"),
        glyph(image, ocr, 'mission-year', (785, 725, 901, 741), MAP_TEXT, f'MISSION YEAR {year}'),
        glyph(image, ocr, 'treasury', (785, 741, 901, 755), MAP_TEXT, f'ENERGY: {credits}', alternate=f'ENEROY: {credits}'),
        area_element(image, 'turn-complete', 'button', 'Turn Complete', (780, 569, 1019, 598), ORANGE, 'painted-outline'),
        glyph(image, ocr, 'turn-complete-label', (833, 574, 977, 591), ORANGE, 'TURN COMPLETE', 'turn-complete'),
    ]
    for name, location, anchor, ink in (
        ('menu', (0, 521, 130, 555), (20, 539), (20, 529, 108, 549)),
        ('commlink', (892, 521, 1024, 557), (920, 539), (913, 529, 1009, 549)),
    ):
        elements.extend((element(name, 'button', name.upper(), hud.button_face(image, location, anchor, hud.HUD_BUTTON),
                                 'painted-control'),
                         glyph(image, ocr, f'{name}-label', ink, ORANGE, name.upper(), name)))
    return {'elements': elements}


def cost_line(image, ocr, cost):
    region = (507, 621, 680, 644)
    palette = {(255, 0, 0)}
    if cost:
        return glyph(image, ocr, 'upheaval-cost', region, palette, 'UPHEAVAL COST: 40 CREDITS', 'info')
    if palette & set(image.crop(region).getdata()):
        raise VisionError('Original policy panel still paints an upheaval charge')
    return None


def paint_policy(image, vision, state, cost):
    draft = state['draft']
    labels = social.read_politics(image, vision.vision)
    if labels != ['FRONTIER', 'POLICE STATE', None, None]:
        raise VisionError(f'Original Transcend Politics options differ: {labels}')
    panels = tree.labeled_buttons(image, vision)
    for identity, selected in (('frontier', not draft['models'][0]), ('police-state', bool(draft['models'][0]))):
        if panels[identity]['highlighted'] != selected:
            raise VisionError('Original active draft and painted policy highlight disagree')
    elements = [
        area_element(image, 'policy-window', 'panel', 'Social Engineering', (123, 197, 903, 517), FRAME, 'painted-frame'),
        area_element(image, 'info', 'panel', 'Policy Information', (263, 577, 760, 681), INSET, 'painted-frame'),
        glyph(image, vision.vision, 'info-title', (401, 580, 626, 602), {(168, 212, 220)}, 'SOCIAL ENGINEERING', 'info'),
    ]
    if cost_item := cost_line(image, vision.vision, cost):
        elements.append(cost_item)
    return {'elements': elements, 'buttons': panels, 'allocation': tree.allocation_paint(image, vision),
            'politics_labels': labels, 'cost': cost}


def paint_quote(image, ocr, selected):
    elements = [
        area_element(image, 'quote', 'dialog', 'Psych Chaplain', (166, 255, 856, 512), FRAME, 'painted-frame'),
        area_element(image, 'quote-caption', 'panel', 'Caption', (176, 264, 847, 292), INSET, 'painted-frame', 'quote'),
        area_element(image, 'quote-message', 'panel', 'Upheaval quote', (382, 291, 847, 345), INSET, 'painted-frame', 'quote'),
        area_element(image, 'portrait', 'graphic', 'Psych Chaplain portrait', (178, 293, 379, 416),
                     {(80, 104, 104), (116, 144, 144), (193, 128, 84)}, 'painted-color-pixels', 'quote'),
        glyph(image, ocr, 'quote-heading', (434, 268, 596, 289), BLUE, 'PSYCH CHAPLAIN', 'quote-caption'),
        glyph(image, ocr, 'quote-line-one', (385, 297, 843, 318), BLUE,
              'SUCH A DRASTIC CHANGE IN OUR SOCIETY WILL COST US 40 ENERGY', 'quote-message'),
        glyph(image, ocr, 'quote-line-two', (385, 318, 843, 337), BLUE,
              'CREDITS TO EFFECT. WE HAVE 111 CREDITS AVAILABLE.', 'quote-message'),
        cost_line(image, ocr, QUOTE),
    ]
    for index, (identity, label, top) in enumerate((('never-mind', 'NEVER MIND.', 426),
                                                    ('pay', 'PAY 40 ENERGY CREDITS.', 448))):
        active = image.getpixel((600, top + 5)) in tree.SELECTED_PALETTE
        if active != (index == selected):
            raise VisionError(f'Original upheaval reply focus has not settled at {label}')
        elements.extend((area_element(image, identity, 'option', label, (181, top, 840, top + 21),
                                      spatial.CONTROL_FILL, 'painted-control', 'quote', selected=active),
                         glyph(image, ocr, f'{identity}-label', (185, top + 2, 361, top + 19), BLACK, label, identity)))
    elements.extend((area_element(image, 'quote-ok', 'button', 'OK', (181, 477, 840, 503), spatial.CONTROL_FILL,
                                  'painted-control', 'quote'),
                     glyph(image, ocr, 'quote-ok-label', (492, 480, 530, 500), BLACK, 'OK', 'quote-ok')))
    return {'elements': elements, 'quoted_cost': QUOTE, 'quoted_reserves': 111, 'selected': selected}


def snapshot(driver, vision, frame, view, expected):
    previous, detail = None, None
    sleep = .25
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        visible, draft, factions = social.read_social(driver)
        if visible != (view != 'map'):
            previous = None
            time.sleep(sleep)
            continue
        state = {'world': original.native(driver), 'difficulty': difficulty.difficulty_code(driver),
                 'factions': factions, 'draft': draft, 'view': view}
        try:
            with vision.Image.open(frame) as source:
                image = source.convert('RGB')
            if image.size != SIZE:
                raise ProtocolError('Original payment viewport differs')
            if view == 'policy':
                native = tree.read_trees(driver)
                paint = paint_policy(image, vision, state, expected)
            elif view == 'quote':
                native = tree.read_trees(driver)
                paint = paint_quote(image, vision.vision, expected)
            else:
                native = None
                paint = paint_map(image, vision.vision, state)
        except VisionError as fault:
            previous, detail = None, str(fault)
            time.sleep(sleep)
            continue
        point = {'id': frame.stem, 'state': state, 'native_social': native, 'paint': paint}
        if point == previous:
            return point
        previous = point
        time.sleep(sleep)
    raise VisionError(f'Original paid-upheaval frame {frame.stem} did not settle: {detail}')


def controls(driver, point, identity):
    paint = point['paint']
    item = paint.get('buttons', {}).get(identity)
    if item is None:
        item, = (element for element in paint['elements'] if element['id'] == identity)
    x, y, right, bottom = item['bounds']
    driver.click((x + right) // 2, (y + bottom) // 2)
    subprocess.run(['xdotool', 'mousemove', '10', '10'], env=driver.env, check=True, timeout=10)
    time.sleep(.25)


def validate_trace(points, paid):
    first = points[0]['state']
    baseline = first['factions']['1']
    initial = next(row for row in first['world']['players'] if row['is_human'])
    if (initial['id'], initial['owned_tech_ids'], baseline['energy']) != (1, [43], 111):
        raise ProtocolError('Original charge fixture lacks declared Gaian technology or reserves')
    if len(first['world']['bases']) != 7 or len(first['world']['units']) != 14:
        raise ProtocolError('Original charge fixture lacks its seven bases and fourteen units')
    for index, point in enumerate(points):
        phase = point['id']
        state = point['state']
        advanced = phase in ('new-year', 'reopened')
        settled_paid = paid and index >= 5
        active = int(settled_paid and advanced)
        pending = int(settled_paid)
        funds = 111 - QUOTE * pending + int(advanced)
        projected = {
            'energy': funds, 'pending_models': [pending, 0, 0, 0], 'models': [active, 0, 0, 0],
            'upheaval_cost_paid': QUOTE if settled_paid and not advanced else 0,
            'pending_ratings': POLICE_STATE if pending else SOCIETY, 'ratings': POLICE_STATE if active else SOCIETY,
        }
        if state['factions']['1'] != projected or state['world']['turn'] != 1 + advanced:
            raise ProtocolError(f'Original payment, ledger or active policy differs at {phase}: {state["factions"]["1"]}')
        if index < 6 and state['world'] != first['world']:
            raise ProtocolError(f'Original pre-turn world changed from policy navigation at {phase}')
        if index < 7 and any(policy != first['factions'][owner] for owner, policy in state['factions'].items() if owner != '1'):
            raise ProtocolError(f'Original human action affected another faction at {phase}')
        if state['view'] != 'map':
            police_draft = 2 <= index <= 4 or bool(active)
            expected_draft = {'models': [int(police_draft), 0, 0, 0], 'ratings': POLICE_STATE if police_draft else SOCIETY}
            if state['draft'] != expected_draft:
                raise ProtocolError(f'Original selected policy draft differs at {phase}')
    end_map = points[-2]['state']
    reopened = points[-1]['state']
    if (end_map['world'], end_map['factions']) != (reopened['world'], reopened['factions']):
        raise ProtocolError('Reopening the original panel changed the settled year')


def capture(case, args, folder):
    fixture = case['input']
    with ExitStack() as cleanup:
        observer = original.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = original.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        sources = social.prepare_game(driver, fixture['profile'])
        difficulty.setup(driver, observer, vision, folder, fixture)
        points = []

        def observe(identity, view='map', expected=None):
            points.append(snapshot(driver, vision, folder / f'{identity}.png', view, expected))
            (folder / 'payment-progress.json').write_text(json.dumps(points, indent=2) + '\n')

        observe('initial-map')
        original.base.raw_key(driver, 'e')
        observe('opened', 'policy', 0)
        controls(driver, points[-1], 'police-state')
        observe('police-draft', 'policy', QUOTE)
        controls(driver, points[-1], 'ok')
        observe('quote-default', 'quote', 0)
        paid = fixture['pay']
        if paid:
            controls(driver, points[-1], 'pay')
            observe('quote-pay-selected', 'quote', 1)
            controls(driver, points[-1], 'quote-ok')
            observe('paid-map')
        else:
            controls(driver, points[-1], 'quote-ok')
            observe('declined-draft', 'policy', QUOTE)
            controls(driver, points[-1], 'cancel')
            observe('cancelled-map')
        original.timing.hold_units(driver)
        opening.wait_turn_complete(driver, vision, folder / 'turn-complete.png')
        observe('held')
        opening.next_turn(driver, vision, folder, 'ordinary-turn', 2)
        observe('new-year')
        original.base.raw_key(driver, 'e')
        observe('reopened', 'policy', 0)
        if [point['id'] for point in points] != fixture['checkpoints']:
            raise ProtocolError('Original payment trace differs from declared checkpoints')
        validate_trace(points, paid)
        metadata = dict(driver.metadata, sources=sources, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': spatial.VIEWPORT_SPACE, 'size': list(SIZE), 'trace': points}


def validate_pair(results):
    declined, paid = (row['output']['trace'] for row in results)
    if declined[:4] != paid[:4]:
        raise ProtocolError('Original payment and decline paths start from different measured states')
    for control, treatment in zip(declined[5:], paid[5:], strict=True):
        left, right = control['state'], treatment['state']
        if left['world'] != right['world'] or any(left['factions'][owner] != right['factions'][owner]
                                                   for owner in ('2', '3', '4', '5', '6', '7')):
            raise ProtocolError(f'Original payment versus decline differs outside Gaian policies at {treatment["id"]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    declared = probe_request(read_json(CASES))['cases']
    if request['cases'] != declared:
        raise ProtocolError('Undeclared original Transcend upheaval case')
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Social Engineering capture: {root}', file=sys.stderr, flush=True)
    metadata, results = None, []
    for case in request['cases']:
        folder = root / case['id']
        folder.mkdir(mode=0o700)
        new_metadata, output = capture(case, args, folder)
        if metadata is not None and new_metadata != metadata:
            raise ProtocolError('Original upheaval runtime and fixture changed across cases')
        metadata = new_metadata
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    validate_pair(results)
    if fingerprint() != digest:
        raise ProtocolError('Original upheaval source changed during execution')
    write_response(dict(metadata, contract=declared[0]['algorithm'], adapter_sha256=digest), results)


if __name__ == '__main__':
    main()
