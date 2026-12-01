#!/usr/bin/env python3
"""Measure original Classic Help’s Drone Riot Details command and city transition."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_artifact_link_viewport_original as paint
from ui import classic_compact_tile_info_original as readers
from ui import classic_city_cycle_viewport_original as city
from ui import classic_datalinks_viewport_original as datalinks
from ui import classic_menu_modes_original as wide
from ui import crossfire_ingame_menu_viewport_original as compact


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-drone-riot-help.json'
WIDE_RECORD = UI / 'observations/smac-gog-classic-menu-modes.json'
COMPACT_RECORD = UI / 'observations/smacx-gog-2.0-crossfire-ingame-menu-viewport.json'
CLASSIC = datalinks.classic
VisionError = datalinks.VisionError


def frozen_boundary(spec):
    reference, reports, _ = readers.frozen_trace(datalinks.PREFIX, CLASSIC.CASES)
    _, camera, _ = readers.frozen_trace(readers.CAMERA_RECORD, readers.camera.CASES)
    # The wide suite has two cases, so select its validated detailed route.
    record = read_json(WIDE_RECORD)
    suite = read_json(wide.CASES)
    detailed = validate_observations(record, suite)['classic-detailed-all-nine-gameplay-cascades']
    wide_help = next(point['locations']['child'] for point in detailed['trace']
                     if point['action']['id'] == 'detailed-help')
    _, cross, _ = readers.frozen_trace(COMPACT_RECORD, compact.CASES)
    compact_help = next(point['menu']['cascade'] for point in cross['trace'] if point['id'] == 'help')
    classic_labels = [row.get('label') for row in wide_help['rows']]
    compact_labels = [row.get('label') for row in compact_help['rows']]
    if classic_labels != compact_labels or classic_labels.count(spec['command']) != 1:
        raise ProtocolError('Frozen wide Classic and compact Crossfire Help rows differ')
    source = camera['source']
    if (reports['size'] != spec['viewport'] or source['case'] != spec['source_case']
            or source['save_checkpoints'] != spec['source_checkpoints']
            or any(reports['source'][key] != source[key]
                   for key in ('case', 'launch_checkpoints', 'save_checkpoints'))
            or reports['source']['sha256'] != source['executable_sha256']):
        raise ProtocolError('Original compact Help differs from the frozen source prefix')
    return reference, source, reports['trace'][:2], camera['trace'][0], compact_help


def fingerprint():
    digest = sha256((readers.fingerprint() + datalinks.fingerprint()).encode())
    for path in (Path(__file__), CASES, WIDE_RECORD, wide.CASES, COMPACT_RECORD,
                 compact.CASES, Path(compact.__file__), Path(city.__file__), Path(paint.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def click_measured(driver, box):
    left, top, right, bottom = box
    if not (0 <= left < right <= 800 and 0 <= top < bottom <= 600):
        raise ProtocolError('Original compact Help input lacks a valid measured viewport rectangle')
    point = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*point)
    return point


def read_help(image, reference, command):
    headers = compact.root_headers(image, 'help')
    body = compact.child_surface(image)
    if body is None or body[3] - body[1] != reference['row_pitch_pixels'] * len(reference['rows']):
        raise VisionError('Original Classic compact Help does not paint the expected complete row count')
    transcript = [None if row.get('separator') else {
        **row, 'shortcut_bleed_rows': max(0, (row['shortcut_bounds'] or row['bounds'])[3] - row['bounds'][3]),
    } for row in reference['rows']]
    panel = compact.child_panel(image, 'help', body, transcript, None)
    target, = (row for row in panel['rows'] if row.get('label') == command)
    return {'headers': headers, **panel, 'command': target}


def read_result(image, ocr, help_menu, base):
    try:
        child = compact.child_surface(image)
    except VisionError:
        child = None
    if child == help_menu['bounds']:
        raise VisionError('Original compact Help cascade remains open')
    original_city = city.city_view(image, ocr, base, 'RESOURCE')
    tour = paint.Paint(image, ocr)
    tour.frame('guide', 'Drone Riot Details tour', (8, 54, 444, 212), colors={paint.editor.OUTLINE})
    tour.frame('guide-body', 'Drone riot topic pane', (16, 77, 430, 175), 'guide', {paint.editor.OUTLINE})
    tour.lines('drone-riot-topic', (23, 85, 416, 171), 5, 'guide-body',
               {0: 'OCCUR WHEN THE NUMBER', 4: 'SHOW YOU SEVERAL MEANS'})
    tour.add('topic-highlight', 'text', 'Highlighted tutorial terms', (23, 85, 416, 171),
             {(132, 192, 200)}, 'painted-highlight', 'guide-body')
    tour.button('continue-tour', 'CONTINUE', (21, 176, 224, 201), 'guide')
    tour.add('end-tour', 'button', 'End Tour', (224, 176, 427, 201), paint.editor.NORMAL,
             'painted-control', 'guide')
    tour.text('end-tour-label', 'END TOUR', (291, 181, 360, 196), paint.editor.BLACK, 'end-tour')
    return {**original_city, 'elements': original_city['elements'] + tour.elements}


def read_ended_tour(image, ocr, base):
    if image.getpixel((40, 181)) in paint.editor.NORMAL and image.getpixel((400, 181)) in paint.editor.NORMAL:
        raise VisionError('Original Drone Riot Details tour is still visible')
    return city.city_view(image, ocr, base, 'RESOURCE')


def read_returned_map(image, ocr):
    painter = CLASSIC.controls.Painter(image, ocr)
    hud = CLASSIC.controls.hud
    painter.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
    painter.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573), hud.TEAL_TEXT, None, verify=True)
    return {'elements': painter.elements}


def capture(args, folder, spec):
    reference, source, frozen, camera_start, help_reference = frozen_boundary(spec)
    origin, target = folder / 'source', folder / '800'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original compact Help needs the frozen OCR model and version')
        save, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, target)
        cleanup.callback(driver.close)
        for metadata in (source_metadata, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Original compact Help differs from the frozen runtime or assets')
        if (count, len(prefix)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Original compact Help differs from the frozen launch and save prefix')
        digest = sha256(save.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original compact Help private save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        datalinks.load_conquer(driver, ocr, target)
        memory = readers.camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        trace = []

        def observe(name, reader, point=None, expected=None):
            def read(image):
                world = CLASSIC.saved.scenario.state(driver)
                if canonical(world) != canonical(camera_start['world']):
                    raise ProtocolError('Original compact Help command changed the guarded scenario projection')
                camera = readers.camera.read_camera(memory)
                if name in ('map', 'menu', 'help') and camera != camera_start['camera']:
                    raise VisionError('Original compact Help prefix has not reached the frozen camera')
                paint = reader(image)
                if expected is not None and paint != expected:
                    raise VisionError('Original compact Help prefix differs from frozen Classic paint')
                return {'world': world, 'camera': camera, 'paint': paint}

            checkpoint = CLASSIC.settling.settle(driver, ocr, target / f'{name}.png', read)
            if point is not None:
                checkpoint['input_viewport_point'] = point
            trace.append({'id': name, **checkpoint})
            return checkpoint['paint']

        def frozen_paint(index):
            return {key: value for key, value in frozen[index]['locations'].items() if key not in ('space', 'size')}

        start = observe('map', lambda image: CLASSIC.original_map.read_hud(image, ocr, False, False),
                        expected=frozen_paint(0))
        menu, = [entry for entry in start['elements'] if entry['id'] == 'menu']
        root = observe('menu', lambda image: CLASSIC.read_menu(image, False),
                       click_measured(driver, menu['bounds']), frozen_paint(1))
        header, = [entry for entry in root['headers'] if entry['label'] == spec['heading']]
        help_menu = observe('help', lambda image: read_help(image, help_reference, spec['command']),
                            click_measured(driver, header['bounds']))
        base, = (item for item in camera_start['world']['bases'] if item['name'] == spec['opened_city'])
        result = observe('result', lambda image: read_result(image, ocr, help_menu, base),
                         click_measured(driver, help_menu['command']['bounds']))
        trace[-1]['camera_changed'] = trace[-1]['camera'] != trace[-2]['camera']
        end_tour, = (item for item in result['elements'] if item['id'] == 'end-tour')
        ended = observe('tour-ended', lambda image: read_ended_tour(image, ocr, base),
                        click_measured(driver, end_tour['bounds']))
        close, = (item for item in ended['elements'] if item['id'] == 'close-city')
        observe('returned-map', lambda image: read_returned_map(image, ocr), click_measured(driver, close['bounds']))
        if any(sha256(path.read_bytes()).digest() != digest for path in (save, copied)):
            raise ProtocolError('Original compact Help changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original compact Drone Riot Details')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-drone-riot-help-', dir=args.artifacts))
    before = fingerprint()
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original compact Drone Riot Details recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
