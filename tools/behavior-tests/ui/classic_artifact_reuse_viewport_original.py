#!/usr/bin/env python3
"""Measure the original compact Classic rejection of a second Artifact link."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_artifact_link_viewport_original as first
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-artifact-reuse-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-artifact-link-viewport.json'
CLASSIC, startup, native = first.CLASSIC, first.startup, first.native
Paint, paint, hud, editor_view = first.Paint, first.paint, first.hud, first.editor_view


def fingerprint():
    digest = sha256(first.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def refusal(image, ocr):
    p = Paint(image, ocr)
    frame = 'refusal'
    p.frame(frame, 'Original used Network Node notice', (144, 86, 655, 279), colors={first.editor.OUTLINE})
    p.text('title', 'SCIENCE OFFICER', (289, 92, 511, 115), parent=frame)
    p.frame('body', 'Already-linked message pane', (348, 118, 650, 237), frame, {first.editor.OUTLINE})
    p.lines('Refusal', (350, 118, 647, 235), 3, 'body', {
        0: 'THE NETWORK NODE AT BUNKER 118 HAS ALREADY',
        1: 'BEEN LINKED TO AN ALIEN ARTIFACT',
        2: 'THE NODE AT ANOTHER BASE',
    })
    art = first.explore.vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('portrait', 'image', 'Science Officer message illustration', art, 'painted-art', frame)
    p.button('ok', 'OK', (149, 248, 649, 275), frame)
    first.explore.campaign(p, 91)
    return {**p.location(), 'result': 'node-already-linked'}


def bunker_tile(image, ocr, occupied):
    p = Paint(image, ocr)
    first.explore.campaign(p, 91)
    p.frame('tile-pane', 'Bunker selected tile pane', (138, 400, 242, 533), colors={hud.GREEN_OUTLINE})
    p.frame('stack', 'Bunker 118 tile occupants', (138, 533, 546, 596), colors={hud.GREEN_OUTLINE})
    seen = paint.text(image, (197, 512, 231, 528), hud.GREEN_TEXT, ocr, compact=True)
    if seen not in ('30,20', '30,2C'):
        raise VisionError(f'Original Bunker 118 selected tile reads {seen!r}')
    p.text('tile', '(30,20)', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    p.add('base-card', 'image', 'Bunker 118 tile card', (143, 539, 208, 587),
          {(235, 200, 96), (212, 150, 87)}, 'painted-glyphs', 'stack')
    if occupied:
        p.frame('unit-pane', 'Surviving Artifact pane', (4, 400, 138, 596), colors={hud.GREEN_OUTLINE})
        p.text('unit', 'ALIEN ARTIFACT', (33, 470, 111, 487), hud.GREEN_TEXT, 'unit-pane')
        p.text('home', 'INDEPENDENT', (11, 495, 106, 506), hud.GREEN_TEXT, 'unit-pane')
        p.text('movement', 'ALREADY MOVED', (10, 506, 115, 517), (255, 0, 0), 'unit-pane',
               alternates=('ALREAGY MOVED',))
        p.text('orders', 'NO ORDERS', (10, 516, 91, 527), hud.GREEN_TEXT, 'unit-pane')
        p.add('resident-artifact', 'selection', 'Resident Alien Artifact tile card', (209, 539, 274, 587),
              {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    elif (28, 80, 99) in set(image.crop((210, 539, 273, 587)).getdata()):
        raise VisionError('Original Bunker preview unexpectedly shows a selected unit card')
    return {**p.location(), 'tile_xy': list(first.BUNKER), 'resident_artifact': occupied}


def rover_map(image, ocr):
    p = Paint(image, ocr)
    editor_view.rover_hud(p, 0)
    first.explore.campaign(p, 91)
    return p.location()


def route(driver, ocr, folder, frozen, spec, menu_button):
    trace = []
    initial = frozen['world']
    placed = first.with_artifact(initial)
    resident = deepcopy(placed)
    x, y = first.BUNKER
    resident['units'][first.ARTIFACT_SLOT].update(x=x, y=y, moves_spent=3,
                                                tile_offset_bytes=native.tile_offset(x, y, 48, 48))
    masks = first.read_facilities(driver, initial)

    def observe(phase, reader, *args, expected=initial, publish=True):
        location = startup.settled(driver, ocr, folder, phase, reader, *args)
        world = CLASSIC.saved.scenario.state(driver)
        current_masks = first.read_facilities(driver, world)
        (folder / f'{phase}-private-world.json').write_text(canonical(world) + '\n')
        (folder / f'{phase}-private-facilities.json').write_text(canonical(current_masks) + '\n')
        if world != expected or current_masks != masks:
            raise ProtocolError(f'Original Classic second Artifact world or facilities differ at {phase}')
        if publish:
            waypoints, tiles = first.explore.travel.native_observe(driver, world, first.TRACK)
            trace.append({'id': phase, 'locations': location, 'world': world, 'waypoints': waypoints, 'tiles': tiles,
                          'node_bit_by_city': [bool(row[1] & 1) for row in current_masks]})
        return location

    def click(layout, identity):
        entry, = (row for row in layout['elements'] if row['id'] == identity)
        startup.click(driver, entry['bounds'])

    def scenario(phase, expected):
        root = observe(phase + '-root', editor_view.root_menu, expected=expected, publish=False)
        entry, = (row for row in root['headers'] if row['label'] == 'SCENARIO')
        startup.click(driver, entry['bounds'])
        return observe(phase, editor_view.scenario_menu, ocr, editor_view.reference_menu(), True,
                       expected=expected, publish=False)

    if [bool(row[1] & 1) for row in masks] != frozen['node_bit_by_city'] or not masks[first.BUNKER_SLOT][1] & 1:
        raise ProtocolError('Original repeat attempt requires the already-used Bunker 118 Network Node')
    editor_view.key(driver, 'ctrl+k')
    observe('editor-reactivated', editor_view.editor_map, ocr, 'rover', False, True)
    editor_view.key(driver, 'v', 'KP_Prior')
    observe('editor-approach-selected', first.tile_view, ocr, False)
    startup.click(driver, menu_button)
    menu = scenario('second-placement-scenario', initial)
    click(menu, 'row-3')
    chooser = observe('second-design-focused', first.create_picker, ocr, True)
    click(chooser, 'player')
    owner = observe('second-owner-focused', first.owner_picker, ocr)
    click(owner, 'ok')
    chooser = observe('second-design-confirmed', first.create_picker, ocr, True, publish=False)
    click(chooser, 'ok')
    menu = scenario('second-deactivation-menu', placed)
    click(menu, 'row-0')
    observe('editor-deactivated', first.deactivated, ocr, expected=placed)
    startup.click(driver, menu_button)
    observe('second-artifact-ready', first.tile_view, ocr, True, expected=placed)
    editor_view.key(driver, 'KP_Prior')
    observe('bunker-view-preview', bunker_tile, ocr, False, expected=placed)
    editor_view.key(driver, 'KP_End')
    observe('approach-view-restored', first.tile_view, ocr, True, expected=placed, publish=False)
    driver.click(*spec['artifact_card_point'])
    observe('second-artifact-reselected', first.tile_view, ocr, True, expected=placed)
    trace[-1]['input_viewport_point'] = spec['artifact_card_point']
    editor_view.key(driver, 'KP_Prior')
    offer = observe('link-offered-again', first.artifact_dialog, ocr, False, expected=placed)
    click(offer, 'link')
    focus = observe('second-link-focused', first.artifact_dialog, ocr, False, True, expected=placed)
    click(focus, 'ok')
    response = observe('second-link-refused', refusal, ocr, expected=resident)
    click(response, 'ok')
    observe('notice-dismissed', rover_map, ocr, expected=resident)
    editor_view.key(driver, 'v', 'KP_Prior', 'KP_Prior')
    observe('surviving-artifact-at-bunker', bunker_tile, ocr, True, expected=resident)
    return trace


def capture(args, directory, spec):
    source, compact, extension = (directory / name for name in ('source', 'first-link', 'second-link'))
    for folder in (source, compact, extension):
        folder.mkdir()
    maps, = validate_observations(read_json(first.PREFIX), read_json(first.explore.CASES)).values()
    frozen, = validate_observations(read_json(PREFIX), read_json(first.CASES)).values()
    first_case, = read_json(first.CASES)['cases']
    if first_case['id'] != spec['first_link_case']:
        raise ProtocolError('Expected the frozen first original Artifact link')
    base_map = maps['trace'][0]
    menu_button, = (row['bounds'] for row in base_map['locations']['elements'] if row['id'] == 'menu')
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, launch, metadata = CLASSIC.source_save.source_capture(args, ocr, source, first_case['input'])
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original second Artifact fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        prior, rng = first.route(driver, ocr, compact, stages[-1]['world'], first_case['input'], base_map)
        if (prior, rng, launch, len(stages), metadata['executable_sha256']) != (
            frozen['trace'], frozen['rng_fixture'], frozen['source']['launch_checkpoints'],
            frozen['source']['save_checkpoints'], frozen['source']['executable_sha256'],
        ):
            raise ProtocolError('First original Artifact link diverged from the frozen source')
        trace = route(driver, ocr, extension, prior[-1], spec, menu_button)
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original second Artifact route changed the private source save')
        ref = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return ref, {'space': first.explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                 'source': {'case': first_case['id'], 'checkpoints': len(prior), 'rng_fixture': rng,
                            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(), 'bytes_preserved': True},
                 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Classic second Artifact case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-artifact-reuse-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original second Artifact recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
