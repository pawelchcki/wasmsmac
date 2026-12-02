#!/usr/bin/env python3
"""Capture the original TRACE930 Colony Pod joining Children of Earth at population seven."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace.base_operations_locations_original import text_geometry
from state_trace import t930_children_of_earth_hab_complex_original as known

CASES = Path(__file__).with_name('cases') / 'colony-t930-capped-join.json'
BLUE = (92, 124, 188)
MENU_INK = (176, 212, 235)
ROW_INK = (120, 164, 212)
FOCUS = (116, 192, 160)
HUD = (116, 156, 56)
PORT = [0, 38]
NAME = 'Children of Earth'
POPULATION_MASKS = {
    7: '81034d5f8f149ca62be2f879fccd571050a17b79da475233ea993017d8e558a6',
    8: 'c581ff01fe5ab78596c450db78fb67ab57fa6fb707032705190c889479c893a2',
}


def require(condition, text):
    if not condition:
        raise ProtocolError(text)


def fingerprint():
    digest = sha256(known.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, Path(sys.modules[text_geometry.__module__].__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def measured_map(driver, trace, image, population):
    elements, details = known.aero.earth.map_view(image, trace, 3031)
    camera = known.rover.map_camera.camera(driver)
    hit = known.aero.fungus.capital.projected_point(camera, PORT, 40)
    require(hit == [384, 288], 'Original loaded city camera misses the observed origin')
    x, y = hit
    elements.append(known.prior.glyph(image, trace, 'city-map-label', (x-52, y+17, x+51, y+29),
                                     known.aero.MAP_GREEN, NAME.upper(), alternate='CHILDRERI OF EARTH'))
    badge = known.paint.bounds(image, (334, 238, 351, 258), {(0, 235, 0)})
    left, top, right, bottom = badge
    ink = known.paint.bounds(image, (left + 1, top + 1, right - 1, bottom - 1), {(0, 0, 0)})
    mask = sha256(bytes(pixel == (0, 0, 0) for pixel in image.crop(ink).getdata())).hexdigest()
    if mask != POPULATION_MASKS[population]:
        raise known.VisionError('Original capital population glyph differs from its calibrated digit')
    elements.extend((known.paint.element('population-badge', 'indicator', str(population), badge, 'painted-fill'),
                     known.paint.element('population-digit', 'text', str(population), ink, 'glyph-mask-digest',
                                         'population-badge', glyph_sha256=mask)))
    return elements, dict(details, capital_viewport_point=hit)


def context_view(image, trace):
    region = (385, 309, 638, 329)
    activate = known.paint.bounds(image, region, known.paint.spatial.CONTROL_FILL)
    ink = known.prior.glyph(image, trace, 'activate-label', (389, 306, 560, 326), MENU_INK,
                            'ACTIVATE UNITS HERE', parent='activate-units-here')
    return [known.paint.element('activate-units-here', 'option', 'Activate Units Here', activate, 'painted-control'), ink], {}


def activation_picker(image, trace):
    title = known.prior.glyph(image, trace, 'activation-title', (210, 187, 813, 211), BLUE, 'SELECT UNIT TO ACTIVATE')
    elements = [title]
    expected = ('VERY GREEN COLONY POD', *(['VERY GREEN (+) RECON ROVER'] * 5),
                'VERY GREEN FUNGICIDAL FUSION FORMERS', 'VERY GREEN FORMERS')
    for i, label in enumerate(expected):
        top = 224 + 40 * i
        row = known.prior.glyph(image, trace, f'row-{i}', (263, top + 8, 586, top + 34), ROW_INK, label)
        elements.append(dict(row, role='option', selected=image.getpixel((211, top)) == FOCUS))
    require([e['id'] for e in elements if e.get('selected')] == ['row-0'], 'Original Colony Pod chooser focus differs')
    focus = known.paint.bounds(image, (209, 224, 263, 262), {FOCUS})
    elements.append(known.paint.element('selected-actor-outline', 'selection-highlight', 'Colony Pod', focus,
                                        'painted-highlight', 'row-0', selected=True))
    elements.extend(known.city.control(image, trace, 'ok', 'OK', (207, 555, 511, 583), (329, 559, 389, 579)))
    elements.extend(known.city.control(image, trace, 'cancel', 'CANCEL', (511, 555, 814, 583), (609, 559, 709, 579)))
    return elements, {}


def selected_view(driver, trace, image):
    elements, details = measured_map(driver, trace, image, 7)
    elements.append(known.prior.glyph(image, trace, 'unit-name', (9, 637, 135, 655), HUD, 'COLONY POD',
                                      alternate='COLONY POX'))
    elements.append(known.prior.glyph(image, trace, 'unit-home', (8, 665, 134, 684), HUD, 'INDEPENDENT'))
    return elements, details


def joined_view(driver, trace, image, *, tip_visible):
    elements, details = measured_map(driver, trace, image, 8)
    first_line = (23, 635, 485, 651)
    if not tip_visible:
        if any(pixel == BLUE for pixel in image.crop(first_line).getdata()):
            raise known.VisionError('Original colony tip has not yet closed')
        return elements, details
    label = text_geometry(image, trace.vision, first_line, BLUE)
    require(label['text'].startswith('YOUR COLONY GROWS BY EXPANDING'), 'Original colony tutorial first line differs')
    window = known.paint.bounds(image, (6, 609, 497, 762), {(35, 59, 34), (49, 78, 44)})
    elements.append(known.paint.element('colony-tip', 'dialog', 'Colony expansion tip', window, 'painted-outline'))
    for i in range(4):
        row_y = 635 + 20 * i
        text = text_geometry(image, trace.vision, (23, row_y, 485, row_y + 16), BLUE)
        elements.append(known.paint.element(f'tip-line-{i}', 'text', text['text'], text['bounds'], 'glyph-pixels', 'colony-tip'))
    elements.extend(known.city.control(image, trace, 'close-tip', 'CLOSE', (20, 722, 478, 750), (218, 727, 277, 745),
                                       parent='colony-tip'))
    return elements, details


def verify(before, after, cap, first, final, pod):
    require(cap['city']['population'] == 7 and 24 not in cap['city']['facilities'],
            'Original source does not match the observed capped capital without a Hab Complex')
    require(first['city']['facilities'] == final['city']['facilities'] == cap['city']['facilities'],
            'Original Colony Pod command changed installed capital facilities')
    require((pod['runtime_id'], pod['owner'], pod['prototype_id'], [pod['x'], pod['y']], pod['home_base_id']) ==
            (12, 1, 0, PORT, -1), 'Original selected actor is not the independent stock Colony Pod')
    require(before['active_selection'] == {'mode': 1, 'selected_native_slot': 12}
            and after['active_selection'] == {'mode': 0, 'selected_native_slot': -1},
            'Original Colony Pod selection does not match the before/after command')
    expected = deepcopy(before['native'])
    city = expected['bases'][39]
    require([city[k] for k in ('owner', 'x', 'y', 'population', 'workers', 'specialists', 'worked_mask',
                              'raw_nutrients', 'raw_minerals', 'project_id')] == [1, *PORT, 7, 5, 2, 63, 35, 1, 71],
            'Original capital does not match the guarded source position and stocks')
    city.update(population=8, workers=6)
    expected['units'] = [dict(unit, runtime_id=unit['runtime_id'] - int(unit['runtime_id'] > 12))
                         for unit in expected['units'] if unit['runtime_id'] != 12]
    require(after['native'] == expected, 'Original Colony Pod join changed native records outside the observed scope')
    require(all(before[key] == after[key] for key in ('all_faction_diplomacy', 'queues', 'prototype_registry', 'world_tiles')),
            'Original Colony Pod join changed guarded relationships, queues, designs or terrain')


def capture(args, source_case, folder):
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (1 << 30):
        raise ProtocolError('Original private runtime requires 4 GiB scratch available')
    sealed, = known.read_json(known.CASES)['cases']
    require(sealed['id'] == source_case['load_fixture'], 'Original Colony Pod source profile differs')
    fixture = sealed['input']
    save, session, worlds, _ = known.inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = known.original.base.FactionVision(), known.rover.menus.glyphs.IngameMenuVision()
        trace = known.Trace(folder, fixture, reader, worlds)
        for component in (setup, reader, trace):
            cleanup.callback(component.vision.close)
        driver = known.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        require(all(driver.metadata[k] == session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Original TRACE930 executable environment differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        require(not any(p.is_file() and p.suffix.lower() == '.sav' for p in saves.iterdir()), 'Private copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        known.prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for p in maps.iterdir():
            if p.is_file() and p.suffix.lower() == '.mp':
                p.unlink()
        terrain = known.prior.pods.farm_resource_map(known.campaign.SITES)
        require(sha256(terrain).hexdigest() == fixture['campaign']['map_sha256'], 'Original startup map source differs')
        (maps / 'PLANET.MP').write_bytes(terrain)
        known.prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = known.orbital.load(driver, trace, folder, save, fixture)
        require(raw == worlds['MY3031']['native'] and raw['turn'] == source_case['native_turn'],
                'Original TRACE930 restored a different native world')
        start = trace.ready_map(driver, 'initial', 3031, world_map=True)
        known.orbital.pointer(driver, start, 'world-map', (800, 657))
        cap = trace.measured(driver, 'capital-located', lambda image: measured_map(driver, trace, image, 7))
        hit = cap['capital_viewport_point']
        cap['secondary_mouse'] = {'viewport_point': hit, 'native_tile': PORT, 'button': 3}
        subprocess.run(['xdotool', 'mousemove', *map(str, hit), 'click', '3'], env=driver.env, check=True, timeout=10)
        context = trace.measured(driver, 'capital-context', lambda image: context_view(image, trace))
        known.orbital.pointer(driver, context, 'activate-units-here', (459, 320))
        picker = trace.measured(driver, 'activate-picker', lambda image: activation_picker(image, trace))
        known.orbital.pointer(driver, picker, 'ok', (359, 569))
        first = trace.measured(driver, 'stock-pod-selected', lambda image: selected_view(driver, trace, image))
        before = trace.worlds[-1]
        slot = source_case['stock_colony_slot']
        pod, = [dict(u) for u in before['native']['units'] if u['runtime_id'] == slot]
        known.rover.production.read_home_bases(driver, [pod])
        require(pod['order_code'] == pod['movement_spent'] == pod['damage'] == 0,
                'Original Colony Pod was not ready at the activation boundary')
        first['key_input'] = {'key': source_case['command']}
        known.original.base.raw_key(driver, source_case['command'])
        tips = trace.measured(driver, 'joined-tip', lambda image: joined_view(driver, trace, image, tip_visible=True))
        after = trace.worlds[-1]
        verify(before, after, cap, first, tips, pod)
        known.orbital.pointer(driver, tips, 'close-tip', (249, 735))
        closed = trace.measured(driver, 'joined-tip-closed', lambda image: joined_view(driver, trace, image, tip_visible=False))
        require(trace.worlds[-1] == after and closed['city'] == tips['city'], 'Closing the original tip changed the settled world')
        known.prior.private_source(copied, fixture['save']['sha256'])
        viewport = fixture['campaign']['viewport']
        for stage in (*trace.trace, loaded['selector'], loaded['summary']):
            stage['locations'].update(space=known.paint.spatial.VIEWPORT_SPACE, size=viewport)
        reference = dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256,
                         replay_source=fixture['save'], source_seal=fixture['source_seal'])
        return reference, dict(viewport_size=viewport, load=loaded, trace=trace.trace,
                               ready_native_actor=pod, native_selected_before=before, native_joined_after=after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{option}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Expected the declared original TRACE930 Colony Pod route')
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not (args.inputs.stat().st_mode | args.artifacts.stat().st_mode) & 0o077,
            'Original TRACE930 raw state and saves require owner-only directories')
    case, = request['cases']
    before = fingerprint()
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original capped-colony join artifacts: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    require(fingerprint() == before, 'Original Colony Pod capture source changed')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [dict(id=case['id'], status='ok', output=output)])


if __name__ == '__main__':
    main()
