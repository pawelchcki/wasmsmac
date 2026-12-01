#!/usr/bin/env python3
"""Capture the original Classic Bunker nutrient notices and the city they select."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import struct
import sys
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_artifact_link_viewport_original as prior
from ui import classic_city_viewport_original as city
from ui import spatial
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-nutrient-shortage-viewport.json'
CLASSIC = prior.CLASSIC
NATIVE = prior.native
START = prior.startup
TRAVEL = prior.explore.travel
SIZE = (800, 600)
FOOD = (116, 156, 56)
POPULATION_OFFSET = 6
NUTRIENTS_OFFSET = 60
TITLE_COLOR = (120, 164, 212)


def fingerprint():
    digest = sha256((prior.fingerprint() + TRAVEL.fingerprint()).encode())
    for path in (Path(__file__), CASES, Path(city.__file__), city.CASES, TRAVEL.SEED_HELPER):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def bunker_stock(driver, bunker):
    with closing(NATIVE.ClassicMemory(driver)) as memory:
        address = NATIVE.BASE_TABLE + NATIVE.BASE_STRIDE * bunker['slot']
        raw = memory.image(address, NATIVE.BASE_STRIDE)
    x, y = struct.unpack_from('<hh', raw)
    nutrients, minerals = struct.unpack_from('<ii', raw, NUTRIENTS_OFFSET)
    if (x, y, raw[4], raw[POPULATION_OFFSET], minerals) != (
            bunker['x'], bunker['y'], bunker['owner'], bunker['population'], bunker['minerals']):
        raise ProtocolError('Original Bunker nutrient field does not belong to the observed city')
    return {'population': raw[POPULATION_OFFSET], 'nutrients': nutrients, 'minerals': minerals}


def nutrient_field(image, ocr, draft):
    p = prior.Paint(image, ocr)
    p.frame('title-frame', 'Set Nutrient Accumulated title frame', (164, 248, 635, 282), colors={prior.editor.OUTLINE})
    p.frame('nutrient-field', 'Set Nutrient Accumulated field', (175, 281, 622, 319), colors={prior.editor.OUTLINE})
    p.text('title', 'SET NUTRIENT ACCUMULATED', (277, 255, 524, 277), parent='title-frame')
    p.text('label', 'NUTRIENT:', (182, 288, 238, 308), TITLE_COLOR, 'nutrient-field')
    selection = (100, 81, 63)
    area = (238, 290, 252, 307)
    if (selection in set(image.crop(area).getdata())) == draft:
        raise VisionError('Original nutrient field selection has not settled')
    if not draft:
        p.add('value-selection', 'selection', 'Selected initial nutrient stock', area, {selection},
              'painted-selection', 'nutrient-field', selected=True)
    p.add('value-glyph', 'text', 'Editable nutrient value', (239, 293, 246, 304),
          {TITLE_COLOR if draft else prior.editor.BLACK}, 'glyph-pixels', 'nutrient-field')
    p.button('ok', 'OK', (176, 320, 398, 346), 'nutrient-field')
    p.button('cancel', 'CANCEL', (399, 320, 621, 346), 'nutrient-field')
    return {**p.location(), 'initial_value_selected': not draft}


def starvation_notice(image, ocr, starvation):
    p = prior.Paint(image, ocr)
    p.frame('notice', 'Psych Chaplain nutrient notice', (144, 86, 655, 325), colors={prior.editor.OUTLINE})
    p.text('title', 'PSYCH CHAPLAIN', (328, 94, 470, 115), parent='notice')
    p.frame('message', 'Nutrient notice message box', (348, 118, 650, 237), 'notice', {prior.editor.OUTLINE})
    fragments = ({0: 'ARE STARVING AT BUNKER 118', 1: 'ABANDONED BY HUNGRY WORKERS'} if starvation
                 else {0: 'BUNKER 118 IS RUNNING LOW ON NUTRIENTS', 2: 'NEEDS'})
    p.lines('nutrient-message', (355, 120, 646, 178), 2 if starvation else 3, 'message', fragments)
    portrait = prior.paint.bounds(image, (154, 120, 344, 235), {(202, 220, 211), (192, 212, 205), (151, 178, 177)})
    p.put('portrait', 'image', 'Psych Chaplain portrait', portrait, 'painted-art', 'notice')
    p.option('zoom', 'ZOOM TO BASE CONTROL', (151, 249, 645, 270), True, 'notice', label_right=307)
    p.add('proceed', 'option', 'Proceed', (151, 270, 645, 292), prior.editor.NORMAL, 'painted-selection',
          'notice', selected=False)
    p.text('proceed-label', 'PROCEED', (155, 272, 220, 289), prior.editor.BLACK, 'proceed')
    p.button('suppress', 'DON’T SHOW AS POPUP', (150, 296, 399, 324), 'notice', alternates=("DON'T SHOW AS POPUP",))
    p.button('ok', 'OK', (397, 296, 647, 324), 'notice')
    map_year(p, 2170)
    return {**p.location(), 'notice': 'starvation' if starvation else 'low-nutrients'}


def map_year(p, year):
    p.text('year', f'MISSION YEAR {year}', (560, 558, 675, 573), prior.hud.TEAL_TEXT)


def city_food(image, ocr, year, intake, demand):
    view = city.read_city(image, ocr, 'PSYCH')
    p = prior.Paint(image, ocr)
    p.text('city-year', str(year), (90, 297, 132, 318), TITLE_COLOR)
    p.text('nutrient-label', 'NUTRIENTS', (245, 263, 316, 283), FOOD, 'resources')
    p.text('nutrient-intake', f'{intake:03}', (342, 263, 367, 283), FOOD, 'resources')
    p.text('nutrient-demand', f'{demand:03}', (373, 263, 398, 283), FOOD, 'resources')
    p.text('nutrient-balance', f'{intake - demand:+04}', (614, 264, 645, 283), (255, 0, 0), 'resources')
    return {**view, 'elements': view['elements'] + p.elements,
            'nutrients': {'intake': intake, 'demand': demand, 'balance': intake - demand}}


def ready_map(image, ocr, year):
    p = prior.Paint(image, ocr)
    map_year(p, year)
    TRAVEL.end_button(p)
    return p.location()


def route(driver, ocr, directory, source, spec, config, baseline):
    trace = []
    last_input = None

    def observe(identity, read, *args, publish=True):
        nonlocal last_input
        layout = START.settled(driver, ocr, directory, identity, read, *args)
        world = CLASSIC.saved.scenario.state(driver)
        stock = bunker_stock(driver, world['bases'][prior.BUNKER_SLOT])
        (directory / f'{identity}-private-stock.json').write_text(canonical(stock) + '\n')
        if publish:
            waypoints, tiles = TRAVEL.native_observe(driver, world, prior.TRACK)
            checkpoint = {'id': identity, 'locations': layout, 'world': world, 'stock': stock,
                          'waypoints': waypoints, 'tiles': tiles}
            if last_input is not None:
                checkpoint['input_viewport_point'] = last_input
            trace.append(checkpoint)
        last_input = None
        return layout, world, stock

    def click(layout, identity):
        nonlocal last_input
        row, = (element for element in layout['elements'] if element['id'] == identity)
        bounds = row['bounds']
        x1, y1, x2, y2 = bounds
        last_input = [(x1 + x2) // 2, (y1 + y2) // 2]
        START.click(driver, bounds)

    def scenario(phase, enabled):
        root, _, _ = observe(f'{phase}-root', prior.editor_view.root_menu, publish=False)
        header, = (row for row in root['headers'] if row['label'] == 'SCENARIO')
        click({'elements': [dict(header, id='scenario')]}, 'scenario')
        return observe(f'{phase}-scenario', prior.editor_view.scenario_menu, ocr,
                       prior.editor_view.reference_menu(), enabled)[0]

    def edit_menu(image):
        return {'elements': prior.facilities.editor.edit_base_menu(image, ocr)}

    start, loaded, stock = observe('loaded-map', prior.explore.baseline.map_view, ocr, False)
    if loaded != source or loaded != baseline['world'] or start != baseline['locations']:
        raise ProtocolError('Original Bunker nutrient fixture differs from the frozen source map')
    if stock != {'population': 1, 'nutrients': 0, 'minerals': 0}:
        raise ProtocolError('Original Bunker does not start with the declared natural stock')
    click(start, 'menu')
    click(scenario('activate-editor', False), 'row-0')
    click(observe('editor-warning', prior.editor_view.warning, ocr, False)[0], 'yes')
    click(observe('editor-consent', prior.editor_view.warning, ocr, True)[0], 'ok')
    observe('editor-enabled', prior.editor_view.editor_map, ocr, 'rover', True, True, publish=False)
    click(start, 'menu')
    observe('editor-map-clean', prior.editor_view.editor_map, ocr, 'rover', False, publish=False)
    CLASSIC.saved.first.press(driver, [{'double': spec['editor_city_point']}])
    bunker = source['bases'][prior.BUNKER_SLOT]
    current, _, _ = observe('bunker-editor-city', prior.city, ocr, bunker, False)
    for population in range(2, 2 + config['population_increases']):
        click(current, 'edit-base')
        menu, _, _ = observe(f'increase-{population}-menu', edit_menu)
        click(menu, 'edit-row-0')
        def increased_city(image):
            world = CLASSIC.saved.scenario.state(driver)
            city_at_bunker = world['bases'][prior.BUNKER_SLOT]
            if city_at_bunker['population'] != population:
                raise VisionError(f'Original Bunker population is still {city_at_bunker["population"]}')
            return prior.city(image, ocr, city_at_bunker, False)

        current, _, stock = observe(f'population-{population}', increased_city)
        if stock['population'] != population or stock['minerals'] != 0:
            raise ProtocolError(f'Original Scenario Editor city stock after increase to {population} is {stock}')

    reserve_edit = config['reserve_edit']
    starvation = reserve_edit is None
    if reserve_edit is not None:
        before_draft = stock
        click(current, 'edit-base')
        menu, _, _ = observe('edit-nutrients-menu', edit_menu)
        item, = (row for row in menu['elements'] if row.get('label') == 'EDIT NUTRIENT')
        click(menu, item['id'])
        observe('initial-nutrient-field', nutrient_field, ocr, False)
        prior.editor_view.key(driver, str(reserve_edit))
        draft, _, pending = observe('draft-nutrient-field', nutrient_field, ocr, True)
        if pending != before_draft:
            raise ProtocolError('Original nutrient draft changed the native base before confirmation')
        click(draft, 'ok')
        current, _, stock = observe('nutrient-stock-applied', prior.city, ocr, dict(bunker, population=6), False)
        if stock != {'population': 6, 'nutrients': reserve_edit, 'minerals': 0}:
            raise ProtocolError('Original nutrient confirmation did not apply the verified stock')

    click(current, 'psych-tab')
    city_stock, _, _ = observe('city-food-before-turn', city_food, ocr, 2169, 8, 12)
    click(city_stock, 'close-city')
    click(start, 'menu')
    click(scenario('deactivate-editor', True), 'row-0')
    observe('editor-deactivated', prior.deactivated, ocr)
    ready, _, _ = observe('ready-for-end-turn', ready_map, ocr, 2169)
    click(ready, 'turn-complete')
    warning, _, _ = observe('end-turn-warning', TRAVEL.warning, ocr, False)
    click(warning, 'yes')
    yes, _, _ = observe('end-turn-selected', TRAVEL.warning, ocr, True)
    readback = TRAVEL.seed_before_turn(driver, directory, config['rng_seed'])
    click(yes, 'ok')
    notice, paused_world, paused_stock = observe('nutrient-notice', starvation_notice, ocr, starvation)
    click(notice, 'ok')
    visible, accepted_world, after = observe('notice-zooms-to-bunker', city_food, ocr, 2170,
                                             7 if starvation else 8, 10 if starvation else 12)
    if (paused_stock['population'], after['population'], after['minerals']) != (
            6, 5 if starvation else 6, 0 if starvation else 6):
        raise ProtocolError('Original Bunker notice or mineral outcome differs from the measured case')
    if paused_world['players'] != accepted_world['players']:
        raise ProtocolError('Original Bunker nutrient notice changed the faction actor rosters')
    click(visible, 'close-city')
    _, restored, final_stock = observe('return-to-map', ready_map, ocr, 2170)
    if restored != accepted_world or final_stock != after:
        raise ProtocolError('Original returning from Bunker changed the settled nutrient outcome')
    return trace, readback


def capture(args, directory, source_case, config, baseline):
    source, compact = directory / 'source', directory / 'compact'
    source.mkdir()
    compact.mkdir()
    spec = source_case['input']
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, _, _ = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        destination = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        destination.parent.mkdir(exist_ok=True)
        copyfile(save, destination)
        START.load_conquer(driver, ocr, compact)
        trace, readback = route(driver, ocr, compact, stages[-1]['world'], spec, config, baseline)
        if destination.read_bytes() != save.read_bytes():
            raise ProtocolError('Original nutrient fixture modified its private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {'space': spatial.VIEWPORT_SPACE, 'size': list(SIZE), 'source_case': source_case['id'],
                      'source_sha256': sha256(prior.PREFIX.read_bytes()).hexdigest(),
                      'rng_fixture': readback, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{key}', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected the declared original Classic nutrient-shortage cases')
    source_case, = read_json(prior.CASES)['cases']
    baseline, = validate_observations(read_json(prior.PREFIX), read_json(prior.explore.CASES)).values()
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='classic-nutrient-shortage-', dir=args.artifacts))
    print(f'Private original Classic nutrient shortage capture {root}', flush=True, file=sys.stderr)
    references, observations = [], []
    for case in suite['cases']:
        work = root / case['id']
        work.mkdir()
        metadata, output = capture(args, work, source_case, case['input'], baseline['trace'][0])
        references.append(metadata)
        (work / 'normalized-payload.json').write_text(canonical(output) + '\n')
        observations.append({'id': case['id'], 'status': 'ok', 'output': output})
    if fingerprint() != before or references[0] != references[1]:
        raise ProtocolError('Original Classic nutrient runtime or recorder changed during capture')
    write_response(dict(references[0], contract=suite['cases'][0]['algorithm'], adapter_sha256=before), observations)


if __name__ == '__main__':
    main()
