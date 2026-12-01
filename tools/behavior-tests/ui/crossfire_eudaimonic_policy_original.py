#!/usr/bin/env python3
"""Observe an original Future Society draft, payment and actual city economy."""

import argparse
from contextlib import ExitStack, closing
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
from state_trace import ai_city_growth_original as city, ai_morgan_free_market_original as policy
from ui import crossfire_upheaval_threshold_original as threshold
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'crossfire-eudaimonic-policy.json'
paid = threshold.paid
WATCH = {'category': 3, 'model': 2, 'availability_tech': 54}
DEFINITION = {'category': 'Future Society', 'initial_name': 'None', 'selected_name': 'Eudaimonic',
              'model': 2, 'prerequisite_id': 54, 'prerequisite_name': 'Eudaimonia'}
EUDAIMONIC = [2, 2, 0, 0, -3, -1, 2, 1, 0, 2, 0]
EFFECT_FIELDS = ('energy_intake', 'energy_intake_2', 'energy_surplus', 'labs_total')
TEAL = {(71, 144, 161)}


def fingerprint():
    digest = sha256(threshold.fingerprint().encode())
    for path in (Path(__file__), CASES, Path(policy.__file__), Path(policy.technology.__file__),
                 Path(city.__file__), Path(city.contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare_game(driver):
    sources = paid.social.prepare_game(driver, 'doctrine-loyalty')
    folder = driver.work / 'game'
    faction, = (path for path in folder.iterdir() if path.is_file() and path.name.lower() == 'gaians.txt')
    rules, = (path for path in folder.iterdir() if path.is_file() and path.name.lower() == 'alphax.txt')
    original_rules = rules.read_bytes()
    model = b'Eudaimonic,      Eudaim,  ++GROWTH, ++ECONOMY, ++INDUSTRY, --MORALE'
    if original_rules.count(model) != 1:
        raise ProtocolError('Original rules do not declare the expected Eudaimonic prerequisite and rating inputs')
    raw = faction.read_bytes()
    suffix = b', ENERGY, 100'
    if raw.count(suffix) != 1 or b', TECH, Eudaim' in raw:
        raise ProtocolError('Original funded faction source could not be verified')
    changed = raw.replace(suffix, suffix + b', TECH, Eudaim')
    faction.write_bytes(changed)
    return {**sources, 'gaian_fixture_sha256': sha256(changed).hexdigest(),
            'stock_rules_sha256': sha256(original_rules).hexdigest()}


def economies(driver, world):
    cities = []
    with closing(paid.original.NativeMemory(driver)) as memory:
        for raw in world['bases']:
            index = raw['runtime_id']
            address = memory.address(city.BASE_TABLE + index * city.BASE_STRIDE)
            decoded = city.contract.decode_base(memory.read(address, city.BASE_STRIDE))
            if any(raw[key] != decoded[key] for key in ('owner', 'x', 'y', 'population')):
                raise ProtocolError('Original city resources do not match the guarded native base identity')
            cities.append({'native_slot': index, **decoded})
    return cities


def paint_future(image, vision, state, cost):
    view = paid.paint_policy(image, vision, state, cost)
    ocr = vision.vision
    draft = state['draft']
    selected = draft['models'][3]
    elements = view['elements']
    elements.append(paid.area_element(image, 'future-society', 'panel', 'Future Society', (136, 423, 735, 495),
                                      paid.FRAME, 'painted-frame'))
    if cost == 0:
        elements.append(paid.glyph(image, ocr, 'future-heading', (364, 429, 509, 447), {(77, 156, 176)},
                                    'FUTURE SOCIETY', 'future-society'))
    for index, name in enumerate(('NONE', None, 'EUDAIMONIC', None)):
        left = 139 + index * 148
        area = (left, 448, left + 148, 472)
        ink = paid.spatial.CONTROL_FILL
        active = image.getpixel((left + 12, 453)) in paid.tree.SELECTED_PALETTE
        available = sum(pixel in ink for pixel in image.crop(area).getdata()) > 100
        if (available, active) != (name is not None, index == selected):
            raise VisionError(f'Original Future Society cell {index} availability/focus differs')
        identity = 'eudaimonic' if index == 2 else f'future-cell-{index}'
        elements.append(paid.area_element(image, identity, 'option' if available else 'cell', name or 'Unavailable',
                                          area, ink if available else paid.INSET, 'painted-control' if available else 'painted-frame',
                                          'future-society', selected=active, available=available, index=index))
        if available:
            elements.append(paid.glyph(image, ocr, f'{identity}-label', (left + 5, 451, left + 143, 468),
                                        paid.BLACK, name, identity))
    active = state['factions']['1']['ratings']
    for row, index, name in ((0, 0, 'economy'), (3, 4, 'morale'), (5, 6, 'growth'), (8, 9, 'industry')):
        value = draft['ratings'][index]
        delta = value - active[index]
        ink = {(0, 255, 0)} if delta > 0 else {(255, 0, 0)} if delta < 0 else paid.BLACK
        top = 230 + row * 22
        display = f'{value:+d}' if value else '0'
        elements.append(paid.glyph(image, ocr, f'future-{name}-rating', (862, top + 3, 880, top + 17), ink, display,
                                    f'rating-{name}', 'O' if value == 0 else None))
    turns = 5 if selected == 2 else 10
    elements.extend((paid.glyph(image, ocr, 'net-income', (268, 625, 370, 640), TEAL, 'NET INCOME: 1', 'info'),
                     paid.glyph(image, ocr, 'breakthrough-forecast', (268, 640, 425, 655), TEAL,
                                f'BREAKTHROUGHS: {turns} TURNS', 'info')))
    return {**view, 'future_model': selected, 'breakthrough_turns': turns}


def snapshot(driver, vision, frame, view, expected):
    previous, detail = None, None
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        visible, draft, factions = paid.social.read_social(driver)
        if visible == (view != 'map'):
            world = paid.original.native(driver)
            state = {'world': world, 'difficulty': paid.difficulty.difficulty_code(driver),
                     'factions': factions, 'draft': draft, 'view': view, 'city_economies': economies(driver, world)}
            try:
                with vision.Image.open(frame) as source:
                    image = source.convert('RGB')
                if image.size != paid.SIZE:
                    raise ProtocolError('Original Future Society viewport differs')
                if view == 'policy':
                    paint = paint_future(image, vision, state, expected)
                elif view == 'quote':
                    paint = paid.paint_quote(image, vision.vision, expected)
                else:
                    paint = paid.paint_map(image, vision.vision, state)
                point = {'id': frame.stem, 'state': state, 'paint': paint,
                         'native_social': paid.tree.read_trees(driver) if visible else None}
                if point == previous:
                    return point
                previous = point
            except VisionError as fault:
                detail, previous = str(fault), None
        else:
            previous = None
        time.sleep(.25)
    raise VisionError(f'Original Eudaimonic frame {frame.stem} did not settle: {detail}')


def validate_trace(points, old, selected, fixture):
    for index, (point, reference) in enumerate(zip(points, old, strict=True)):
        actual = point['state']
        expected = deepcopy(reference['state'])
        human = expected['world']['players'][0]
        human['owned_tech_ids'] = fixture['starting_tech_ids']
        advanced = index >= 7
        if selected and advanced:
            human['research_accumulated'] += 1
        current, pending = (int(selected and advanced) * 2, int(selected and index >= 5) * 2)
        faction = expected['factions']['1']
        faction['models'] = [0, 0, 0, current]
        faction['pending_models'] = [0, 0, 0, pending]
        faction['ratings'] = EUDAIMONIC if current else paid.SOCIETY
        faction['pending_ratings'] = EUDAIMONIC if pending else paid.SOCIETY
        draft_changed = 2 <= index <= 4 or bool(current)
        if expected['draft'] is not None:
            expected['draft'] = {'models': [0, 0, 0, 2 if draft_changed else 0],
                                 'ratings': EUDAIMONIC if draft_changed else paid.SOCIETY}
        if {key: value for key, value in actual.items() if key != 'city_economies'} != expected:
            raise ProtocolError(f'Original Future Society native state differs from the guarded route at {point["id"]}')
        city_row = actual['city_economies'][0]
        projected = draft_changed or bool(pending)
        values = (3, 3, 3, 2) if projected else (2, 2, 2, 1)
        if tuple(city_row[name] for name in EFFECT_FIELDS) != values:
            raise ProtocolError(f'Original Eudaimonic city yields differ at {point["id"]}')


def validate_pair(results):
    control, treated = (case['output']['trace'] for case in results)
    if control[:4] != treated[:4]:
        raise ProtocolError('Original paid and declined Eudaimonic routes do not match through the quote')
    for a, b in zip(control[5:], treated[5:], strict=True):
        cities = deepcopy(a['state']['city_economies'])
        for field in EFFECT_FIELDS:
            cities[0][field] += 1
        if cities != b['state']['city_economies']:
            raise ProtocolError(f'Original two-route city economics changed outside measured Eudaimonic fields at {b["id"]}')


def capture(case, args, folder, frozen):
    fixture = case['input']
    with ExitStack() as cleanup:
        observer = paid.original.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = paid.original.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        driver = paid.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        sources = prepare_game(driver)
        paid.difficulty.setup(driver, observer, vision, folder, fixture)
        model = policy.read_model(driver, WATCH)
        if model != DEFINITION:
            raise ProtocolError(f'Original loaded Future Society definition differs: {model}')
        points = []

        def observe(identity, view='map', expected=None):
            points.append(snapshot(driver, vision, folder / f'{identity}.png', view, expected))
            (folder / 'eudaimonic-progress.json').write_text(json.dumps(points, indent=2) + '\n')

        def open_policy(identity):
            paid.original.base.raw_key(driver, 'e')
            observe(identity, 'policy', 0)

        def click(control):
            paid.controls(driver, points[-1], control)

        observe('initial-map')
        open_policy('opened')
        click('eudaimonic')
        observe('eudaimonic-draft', 'policy', paid.QUOTE)
        click('ok')
        observe('quote-default', 'quote', 0)
        selected = fixture['pay']
        if selected:
            click('pay')
            observe('quote-pay-selected', 'quote', 1)
            click('quote-ok')
            observe('paid-map')
        else:
            click('quote-ok')
            observe('declined-draft', 'policy', paid.QUOTE)
            click('cancel')
            observe('cancelled-map')
        paid.original.timing.hold_units(driver)
        paid.opening.wait_turn_complete(driver, vision, folder / 'turn-complete.png')
        observe('held')
        paid.opening.next_turn(driver, vision, folder, 'ordinary-turn', 2)
        observe('new-year')
        open_policy('reopened')
        if [point['id'] for point in points] != fixture['checkpoints']:
            raise ProtocolError('Original Eudaimonic steps differ from the declared recording')
        validate_trace(points, frozen, selected, fixture)
        metadata = dict(driver.metadata, sources=sources, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': paid.spatial.VIEWPORT_SPACE, 'size': list(paid.SIZE), 'trace': points, 'model': model}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Transcend Eudaimonic inputs')
    paid_record = threshold.limits.PAID_RECORD
    earlier = read_json(paid_record)
    previous = validate_observations(earlier, read_json(paid.CASES))
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Future Society capture: {root}', file=sys.stderr, flush=True)
    runtime, results = None, []
    for case, control in zip(request['cases'], (threshold.DECLINED_CASE, threshold.limits.PAID_CASE), strict=True):
        folder = root / case['id']
        folder.mkdir(mode=0o700)
        metadata, output = capture(case, args, folder, previous[control]['trace'])
        if runtime is not None and runtime != metadata:
            raise ProtocolError('Original Future Society runtime or fixture changed across cases')
        runtime = metadata
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    validate_pair(results)
    if fingerprint() != digest or runtime['executable_sha256'] != earlier['reference']['executable_sha256']:
        raise ProtocolError('Original Future Society source or executable changed')
    write_response(dict(runtime, contract=request['cases'][0]['algorithm'], adapter_sha256=digest,
                        paid_reference_sha256=sha256(paid_record.read_bytes()).hexdigest()), results)


if __name__ == '__main__':
    main()
