#!/usr/bin/env python3
"""Capture the original Build Base decision for two Colony Pod designs at one coastal land base."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace.base_operations_locations_original import text_geometry
from state_trace.world_locations_original import tiles_at_checkpoint
from ui import workshop_sea_colony_original as sea
from ui.classic_scenario_base_population_original import population_badge
from ui.vision import VisionError

CASES = Path(__file__).with_name('cases') / 'colony-port-build.json'
DESIGNS = {'authored-armored-sea-colony': 68, 'stock-land-colony': 0}
REFUSAL = 'LAND UNITS MAY NOT PERFORM THIS FUNCTION IN SEA SQUARES, AND VICE VERSA.'


def fingerprint():
    digest = sha256(sea.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, Path(sys.modules[population_badge.__module__].__file__),
                 Path(sys.modules[text_geometry.__module__].__file__),
                 Path(sys.modules[tiles_at_checkpoint.__module__].__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def original_checkpoint(driver, frame, vision, step, design, population, has_pod, editor_active, *, warning=False):
    """Settle native world and painted controls in the same viewport and phase."""
    deadline = time.monotonic() + 15
    last = None
    failure = None
    ocr = vision.vision
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        state = sea.native(driver)
        try:
            if state['modal_state'] != 0 or state['editor'] != {'active': editor_active, 'used': True}:
                raise VisionError('Original port action does not match the map/editor phase')
            port = state['world']['bases'][0]
            if [port[k] for k in ('owner', 'x', 'y', 'population')] != [1, *sea.HOME, population]:
                raise VisionError('Original Gaia port population or site has not reached the observed phase')
            actor = next((u for u in state['world']['units'] if u['runtime_id'] == sea.UNIT), None)
            if has_pod and (actor is None or [actor[k] for k in ('owner', 'x', 'y', 'prototype_id', 'home_base_id',
                                                               'movement_spent', 'damage', 'work', 'order_code')]
                            != [1, *sea.HOME, design, 0, 0, 0, 0, 0]):
                raise VisionError('Native Colony Pod identity, position or movement does not match')
            if not has_pod and actor is not None:
                raise VisionError('Original land Colony Pod has not left the native roster')
            if step in ('build-ready', 'build-refused') and state['map_selection'] != {'mode': 1, 'unit_runtime_id': sea.UNIT}:
                raise VisionError('Original Colony Pod is not actually selected')
            terrain = tiles_at_checkpoint(driver, state['world']['map'])
            with vision.Image.open(frame) as source:
                image = source.convert('RGB')
            if image.size != sea.VIEWPORT:
                raise VisionError('Original port observation requires the pinned viewport')
            elements = sea.GUN.menu_button(image, ocr)
            elements.append(sea.source_text(image, ocr, 'port', (477, 328, 584, 343), (16, 228, 0), "GAIA'S LANDING"))
            badge = population_badge(image, ocr, (478, 261, 495, 282), population)
            elements.extend((sea.element('population-badge', 'indicator', str(population), badge['bounds'], 'painted-fill'),
                             sea.element('population-digit', 'text', str(population), badge['digit']['bounds'],
                                         'glyph-pixels', 'population-badge')))
            if step in ('build-ready', 'build-refused'):
                selected = text_geometry(image, ocr, (9, 637, 134, 656), (116, 156, 56))
                label = 'SEA COLONY POD' if design == 68 else 'COLONY POD'
                normalized = {'SEA COLONY POX': 'SEA COLONY POD', 'COLONY POX': 'COLONY POD'}.get(
                    selected['text'], selected['text'])
                if normalized != label:
                    raise VisionError('Original selected Colony Pod glyphs differ from native design')
                elements.append(sea.element('selected-pod', 'text', label, selected['bounds'], 'glyph-pixels'))
                coordinate_box = (178, 676, 243, 696)
                green = (116, 156, 56)
                coords = sea.GUN.common.text(image, coordinate_box, green, ocr, compact=True)
                if coords != '(19,67)':
                    raise VisionError('Original port tile HUD differs from the native selected tile')
                elements.append(sea.element('tile-hud', 'text', coords, sea.bounds(image, coordinate_box, {green}),
                                            'glyph-pixels'))
            if warning:
                text = text_geometry(image, ocr, (250, 522, 780, 543), (232, 212, 140))
                if text['text'] != REFUSAL:
                    raise VisionError('Actual land/sea Colony action refusal has not painted')
                elements.append(sea.element('domain-refusal', 'text', REFUSAL, text['bounds'], 'glyph-pixels'))
            current = dict(id=step, input=None, state=state, terrain=terrain,
                           locations=dict(space=sea.spatial.VIEWPORT_SPACE, size=list(image.size), elements=elements))
            if current == last:
                return current
            last = current
        except (VisionError, ValueError) as issue:
            last, failure = None, issue
        time.sleep(.15)
    raise ProtocolError(f'Original port checkpoint {step} did not settle: {failure}')


def validate_join(before, after, *, sea_pod):
    expected = deepcopy(before['state'])
    if not sea_pod:
        expected['world']['units'] = [row for row in expected['world']['units'] if row['runtime_id'] != sea.UNIT]
        expected['world']['bases'][0].update(population=2, workers=2)
        expected['map_selection'] = {'mode': 1, 'unit_runtime_id': 0}
    if expected != after['state'] or before['terrain'] != after['terrain']:
        raise ProtocolError('Original Build Base changed state outside the settled port-action scope')


def capture(args, directory, case):
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (1 << 30):
        raise ProtocolError('Original private runtime requires 4 GiB scratch available')
    design = DESIGNS[case['placed_design']]
    selected_step = 'focus-authored-pod' if design == 68 else 'open-create-unit'
    prefix = read_json(sea.CASES)['cases'][0]['input']
    with ExitStack() as stack:
        observer = sea.START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = sea.START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = sea.GUN.IngameMenuVision()
        stack.callback(reader.close)
        driver = sea.START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        fixture = sea.private_source(driver, prefix['fixture'])
        sea.START.setup(driver, observer, vision, directory, case['seed'])
        reached, history = set(), []
        for step in prefix['steps']:
            if 'target' in step:
                sea.GUN.COPTER.check_input(history[-1], step)
            sea.original.CONTROLS.send_control(driver, step['input'])
            if step['view'] == 'workshop':
                sea.original.CONTROLS.send_control(driver, ['move', 26, 32])
            reached.add(step['id'])
            history.append(sea.observe(driver, directory / f"prefix-{step['id']}.png", vision, reader, step,
                                       history[0] if history else None, reached))
            if step['id'] == selected_step:
                break
        coast = sea.coast.coast_state(driver, history[0]['world'])
        if coast != sea.coast.contract.COAST:
            raise ProtocolError('The original port fixture does not match the known coastal map')
        chooser = history[-1]
        focus, = [e for e in chooser['locations']['elements'] if e['role'] == 'option' and e.get('selected')]
        expected = ('create-option-5', 'SEA COLONY POD') if design == 68 else ('create-option-0', 'COLONY POD')
        if (focus['id'], focus['label']) != expected:
            raise ProtocolError('The original Create Unit chooser focused a different design')
        place = next(step for step in prefix['steps'] if step['id'] == 'place-authored-pod')
        sea.GUN.COPTER.check_input(chooser, place)
        sea.original.CONTROLS.send_control(driver, place['input'])
        placed = original_checkpoint(driver, directory / 'placed.png', vision, 'placed', design, 1, True, True)
        placed['input'] = {'click_viewport_point': place['input'], 'source_element': place['target']}
        sea.original.CONTROLS.send_control(driver, 'ctrl+k')
        disabled = original_checkpoint(driver, directory / 'editor-deactivated.png', vision, 'editor-deactivated',
                                       design, 1, True, False)
        disabled['input'] = {'key': 'ctrl+k'}
        sea.original.CONTROLS.send_control(driver, 'Tab')
        ready = original_checkpoint(driver, directory / 'build-ready.png', vision, 'build-ready', design, 1, True, False)
        ready['input'] = {'key': 'Tab'}
        sea.original.CONTROLS.send_control(driver, case['action'])
        sea_pod = design == 68
        end = original_checkpoint(driver, directory / 'build-result.png', vision,
                                  'build-refused' if sea_pod else 'joined', design, 1 if sea_pod else 2,
                                  sea_pod, False, warning=sea_pod)
        end['input'] = {'key': case['action']}
        validate_join(ready, end, sea_pod=sea_pod)
        result = dict(viewport_size=list(sea.VIEWPORT), coast=coast, chooser=chooser['locations'],
                      trace=[placed, disabled, ready, end])
        reference = dict(driver.metadata, **fixture, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256)
        return reference, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared two original port Colony Pod paths')
    before = fingerprint()
    metadata = None
    results = []
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        print(f'Private original Colony Pod artifacts: {directory}', file=sys.stderr, flush=True)
        reference, result = capture(args, directory, case['input'])
        if metadata is not None and metadata != reference:
            raise ProtocolError('The two original port runs use different metadata')
        metadata = reference
        results.append(dict(id=case['id'], status='ok', output=result))
    if fingerprint() != before:
        raise ProtocolError('The original port observer changed during capture')
    write_response(dict(metadata, contract='ui.colony_port_build.v1', adapter_sha256=before), results)


if __name__ == '__main__':
    main()
