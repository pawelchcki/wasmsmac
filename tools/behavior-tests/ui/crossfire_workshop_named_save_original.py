#!/usr/bin/env python3
"""Trace original compact named Workshop design through Save and a cold Load."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_compact_save_restart_original as cold
from ui import crossfire_individual_upgrade_original as individual
from ui import crossfire_workshop_named_done_cancel_original as named
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-workshop-named-save.json'
AUTHORED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json'
COLD = UI / 'observations/smacx-gog-2.0-crossfire-compact-save-restart.json'
AUTHOR_STEPS = ('done-editor', 'done-typed', 'done-named', 'publish')
DEFAULT_FILENAME = 'DEIRDRE OF THE GAIANS, 2101.SAV'
DEFAULT_FILENAME_GLYPH = '19fc2abb00080ed7576a9f2d94a8d7d0d65e16e5382759ee27c2722ec5affe59'
COMPACT, ADAPTER = named.COMPACT, named.FUNDED_ADAPTER
ALGORITHM = 'ui.crossfire_workshop_named_save.v1'


def fingerprint():
    digest = sha256(named.fingerprint().encode() + individual.fingerprint().encode()
                    + cold.PREFS.fingerprint().encode() + cold.files.fingerprint().encode())
    for path in (Path(__file__), CASES, AUTHORED, COLD, Path(cold.__file__), Path(cold.cold.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def reference(spec):
    suite = read_json(named.CASES)
    record = read_json(AUTHORED)
    output, = validate_observations(record, suite).values()
    source = suite['cases'][0]['input']
    reboot = read_json(COLD)
    validate_observations(reboot, read_json(cold.CASES))
    if (record['repeat'] != 2 or reboot['repeat'] != 2 or spec['fixture'] != source['fixture']
            or spec['name'] != source['name'] or spec['author_steps'] != list(AUTHOR_STEPS)
            or spec['filename'] != 'RAYTRACE.SAV'):
        raise ProtocolError('Original compact named save requires the verified authoring and cold Load routes')
    fixture, prefix, prior, _ = named.reference(source)
    metadata = record['reference']
    for key in ('assets_sha256', 'engine_version', 'executable_sha256', 'map_sha256'):
        if metadata[key] != prior[key] or metadata[key] != reboot['reference'][key]:
            raise ProtocolError(f'Original compact named save sources differ on {key}')
    if metadata['gaian_source'] != prior['gaian_source']:
        raise ProtocolError('Original compact named save has a different private faction source')
    return fixture, prefix, metadata, source, {point['id']: point for point in output['trace']}


def create_design(driver, vision, directory, fixture, prefix, source, previous_record):
    trace = named.prepare_draft(driver, vision, directory, fixture, prefix)
    prior = trace[-1]['native']
    stock = ADAPTER.map_state(prior)
    written = ADAPTER.map_state(previous_record['publish']['native'])
    steps = {step['id']: step for step in source['steps']}
    for identity in AUTHOR_STEPS:
        step = steps[identity]
        named.perform(driver, step, prior, fixture, source['name'])
        point = COMPACT.settle(
            driver, vision, directory / 'paired-setup' / f'{identity}.png',
            lambda image: named.observe(driver, image, vision, step, source, stock, written)
        )
        prior = point['native']
        if prior != previous_record[identity]['native']:
            raise ProtocolError(f'Original compact named save authoring differs at {identity}')
    return point


def measured_button(identity, button, parent):
    return (
        element(identity, 'button', button['label'], button['bounds'], 'painted-control', parent),
        element(f'{identity}-label', 'text', button['label'], button['glyph_bounds'], 'glyph-pixels', identity),
    )


def filename_glyph(image, vision, identity, area, color, name, parent):
    data = COMPACT.text(image, vision, area, {color})
    if data['label'] not in (name, 'RAYTRACE.SAY'):
        raise COMPACT.VisionError(f'Original compact filename glyphs differ: {data["label"]}')
    left, top, right, bottom = data['bounds']
    mask = bytes(pixel == color for pixel in image.crop((left, top, right, bottom)).getdata())
    return element(identity, 'text', name, data['bounds'], 'glyph-pixels', parent,
                   glyph_sha256=sha256(mask).hexdigest())


def save_view(image, vision, name=None):
    observed = cold.save_view(image, vision)
    navy, blue = cold.files.NAVY, cold.files.BLUE
    items = [
        element('save-list', 'list', 'Visible Save file list', observed['file_list']['bounds'], 'painted-fill'),
        element('save-parent', 'option', '..', observed['file_entries'][0]['bounds'],
                'painted-highlight', 'save-list', selected=True),
        element('save-auto', 'text', 'AUTO', observed['file_entries'][1]['bounds'], 'glyph-pixels', 'save-list'),
        element('save-filename', 'field', 'Filename', observed['field']['bounds'], 'painted-frame', focused=True),
    ]
    if name is not None:
        items.append(filename_glyph(image, vision, 'typed-filename', (252, 297, 410, 311), blue,
                                    name, 'save-filename'))
    else:
        selection = bounds(image, (251, 296, 548, 313), {blue})
        glyph, digest = individual.menu.glyph(image, (254, 298, 432, 311), {navy})
        if digest != DEFAULT_FILENAME_GLYPH:
            raise COMPACT.VisionError('Original compact Save default filename glyphs differ')
        items.extend((
            element('save-default-selection', 'selection', DEFAULT_FILENAME, selection,
                    'painted-selection', 'save-filename', selected=True),
            element('save-default-name', 'text', DEFAULT_FILENAME, glyph, 'glyph-pixels', 'save-default-selection'),
        ))
    for identity, button in observed['controls'].items():
        items.extend(measured_button(f'save-{identity}', button, None))
    return {'elements': items, 'title_clipped': observed['title_clipped']}


def load_view(image, vision, name):
    files = cold.files
    row_glyph = filename_glyph(image, vision, 'selected-file-name', (279, 279, 394, 294), files.NAVY,
                               name, 'selected-save')
    title = COMPACT.text(image, vision, (350, 202, 450, 227), {files.TEAL}, 'LOAD')
    auto = COMPACT.text(image, vision, (278, 255, 445, 277), {files.BLUE}, 'AUTO')
    items = [
        element('load', 'dialog', 'LOAD',
                bounds(image, (241, 195, 577, 590), {files.INNER_FRAME}), 'painted-frame'),
        element('load-title', 'text', title['label'], title['bounds'], 'glyph-pixels', 'load'),
        element('load-list', 'list', 'Visible Load file list',
                bounds(image, (255, 227, 561, 519), {files.NAVY}), 'painted-fill', 'load'),
        element('load-auto', 'text', auto['label'], auto['bounds'], 'glyph-pixels', 'load-list'),
        element('selected-save', 'option', name, bounds(image, (254, 278, 564, 300), files.SELECTED_FILL),
                'painted-highlight', 'load-list', selected=True),
        row_glyph,
        element('load-filename', 'field', 'Filename',
                bounds(image, (258, 522, 560, 546), {files.BLUE}), 'painted-frame', 'load', focused=True),
        element('load-filename-selection', 'selection', name,
                bounds(image, (261, 526, 558, 543), {files.BLUE}), 'painted-selection', 'load-filename',
                selected=True),
        filename_glyph(image, vision, 'loaded-filename-text', (263, 529, 356, 541), files.NAVY,
                       name, 'load-filename-selection'),
    ]
    for identity, label, area in (('ok', 'OK', (257, 546, 409, 572)),
                                  ('cancel', 'CANCEL', (408, 546, 561, 572))):
        button = COMPACT.button(image, vision, area)
        if button['label'] != label:
            raise COMPACT.VisionError('Original compact Load button paint differs')
        items.extend(measured_button(f'load-{identity}', button, 'load'))
    return {'elements': items}


def quit_view(image, vision, selection):
    quote = individual.QUOTE
    title = COMPACT.text(image, vision, (285, 94, 512, 111), COMPACT.BLUE, "SID MEIER'S ALPHA CENTAURI")
    question = COMPACT.text(image, vision, (331, 115, 647, 247), COMPACT.BLUE, 'DO YOU REALLY WANT TO QUIT?')
    items = [
        element('quit', 'dialog', 'Quit', individual.outline(image), 'painted-outline'),
        element('quit-title', 'text', title['label'], title['bounds'], 'glyph-pixels', 'quit'),
        element('quit-question', 'text', question['label'], question['bounds'], 'glyph-pixels', 'quit'),
        element('quit-illustration', 'image', 'Planetfall illustration',
                bounds(image, (145, 118, 350, 241), {quote.PORTRAIT_OUTLINE}), 'painted-frame', 'quit'),
    ]
    focus = []
    for index, (identity, label, prefix) in enumerate((
        ('quit-no', 'OOPS, NO, WAIT!', 'OOPS'), ('quit-yes', 'YES, THAT’S AN ORDER MISTER!', 'YES'),
    )):
        top = 249 + 22 * index
        area = (152, top, 646, top + 22)
        selected = image.getpixel((590, top + 8)) in quote.CHOICE_HIGHLIGHT
        ink = COMPACT.text(image, vision, (155, top + 3, 353, top + 19), COMPACT.DARK)
        if not ink['label'].startswith(prefix):
            raise COMPACT.VisionError('Original compact Quit text has not settled')
        items.extend((
            element(identity, 'option', label, bounds(image, area, named.PAINT.spatial.CONTROL_FILL),
                    'painted-control', 'quit', selected=selected),
            element(f'{identity}-label', 'text', label, ink['bounds'], 'glyph-pixels', identity),
        ))
        if selected:
            focus.append(index)
            items.append(element('quit-focus', 'selection-highlight', label,
                                 bounds(image, area, quote.CHOICE_HIGHLIGHT), 'painted-highlight',
                                 identity, selected=True))
    if focus != [selection]:
        raise COMPACT.VisionError('Original compact Quit selection has not settled')
    button = COMPACT.button(image, vision, (151, 299, 648, 321))
    if button['label'] != 'OK':
        raise COMPACT.VisionError('Original compact Quit OK control was not observed')
    items.extend(measured_button('quit-ok', button, 'quit'))
    return {'elements': items, 'selection': selection}


def summary_view(image, vision):
    observed = cold.summary_view(image, vision)
    items = [
        element('load-summary', 'dialog', 'Load summary', observed['frame'], 'painted-frame'),
        element('summary-portrait', 'image', 'Gaian leader portrait', observed['portrait']['bounds'],
                'painted-frame', 'load-summary'),
        element('summary-info', 'panel', 'Saved game information', observed['information_panel']['bounds'],
                'painted-frame', 'load-summary'),
    ]
    for identity in ('difficulty', 'leader', 'year'):
        label = observed[identity]
        parent = 'load-summary' if identity == 'difficulty' else 'summary-info'
        items.append(element(f'summary-{identity}', 'text', label['label'], label['bounds'], 'glyph-pixels', parent))
    for identity, button in observed['controls'].items():
        items.extend(measured_button(f'summary-{identity}', button, 'load-summary'))
    return {'elements': items}


def capture(args, case, directory):
    spec = case['input']
    filename = spec['filename']
    fixture, prefix, prior, source, recorded = reference(spec)
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(cold.PREFS.sink.private_sink(directory))
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = cold.PREFS.sink.SINK
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact named save requires the declared physical viewport')
        faction, map_digest = named.prepare_source(driver, prior)
        game = driver.work / 'game'
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        authored = create_design(driver, vision, directory, fixture, prefix, source, recorded)
        saved = authored['native']
        trace = [dict(authored, id='before-save')]
        target = game / 'saves' / filename
        if target.exists():
            raise ProtocolError('Original compact named private Save filename already exists')

        def settled(identity, read, modal):
            def read_state(image):
                paint = read(image)
                state = None if modal is None else ADAPTER.read_native(driver)
                if state is not None and state != dict(saved, modal_state=modal):
                    raise COMPACT.VisionError(f'Waiting for original compact named save state at {identity}')
                return {'id': identity, 'native': state, 'paint': {
                    'space': named.PAINT.spatial.VIEWPORT_SPACE, 'size': list(image.size), **paint,
                }}
            point = COMPACT.settle(driver, vision, directory / f'{identity}.png', read_state)
            trace.append(point)
            return point

        COMPACT.original.base.raw_key(driver, 'ctrl+s')
        settled('save-open', lambda image: save_view(image, vision), 1)
        subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '65', '--', filename],
                       env=driver.env, check=True, timeout=12)
        typed = settled('save-typed', lambda image: save_view(image, vision, filename), 1)
        driver.key('Enter')
        settled('save-written', lambda image: named.WORKSHOP.layout.read_map(image, vision, 2101), 0)
        payload = target.read_bytes()
        if not payload:
            raise ProtocolError('Original compact named Save wrote an empty file')

        COMPACT.original.base.raw_key(driver, 'ctrl+q')
        settled('quit-default', lambda image: quit_view(image, vision, 0), 1)
        driver.key('ArrowDown')
        settled('quit-selected', lambda image: quit_view(image, vision, 1), 1)
        old = driver.process
        driver.key('Enter')
        exit_status = old.wait(timeout=20)
        driver.process = subprocess.Popen([str(driver.wine), str(game / 'terranx.exe')],
                                          cwd=game, env=driver.env, stdout=driver.log, stderr=driver.log)
        if driver.process.pid == old.pid:
            raise ProtocolError('Original compact named Load did not start a distinct game process')
        load = COMPACT.sliding(driver, vision, directory, 'cold-title', 'LOAD GAME')
        trace.append({'id': 'cold-title', 'native': None, 'paint': {
            'space': named.PAINT.spatial.VIEWPORT_SPACE, 'size': fixture['viewport'],
            'elements': [element('title-load', 'option', 'LOAD GAME', load, 'glyph-pixels')],
        }})
        COMPACT.click(driver, load)
        load_selector = settled('load-open', lambda image: load_view(image, vision, filename), None)
        filename_masks = {row['glyph_sha256'] for point in (typed, load_selector)
                          for row in point['paint']['elements'] if 'glyph_sha256' in row}
        if len(filename_masks) != 1 or target.read_bytes() != payload:
            raise ProtocolError('Original compact named Load filename glyphs or private save bytes differ')
        driver.key('Enter')
        settled('load-summary', lambda image: summary_view(image, vision), 1)
        driver.key('Enter')

        steps = {step['id']: step for step in source['steps']}
        restored = ADAPTER.map_state(saved)
        for after in spec['after_load']:
            identity, route = after['id'], after['route']
            step = dict(steps[route], id=identity, published=True)
            if identity != 'loaded-map':
                named.perform(driver, step, trace[-1]['native'], fixture, source['name'])
            point = COMPACT.settle(
                driver, vision, directory / f'{identity}.png',
                lambda image: named.observe(driver, image, vision, step, source, restored, restored)
            )
            if point['native']['map_selection'] != saved['map_selection']:
                raise ProtocolError(f'Original compact named Load changed actor selection at {identity}')
            trace.append(point)
        if target.read_bytes() != payload or COMPACT.small.device(driver) != desktop:
            raise ProtocolError('Original compact named save changed its file or physical display')
        metadata = dict(driver.metadata, contract=ALGORITHM, map_sha256=map_digest, gaian_source=faction,
                        author_reference_sha256=sha256(AUTHORED.read_bytes()).hexdigest(),
                        cold_save_reference_sha256=sha256(COLD.read_bytes()).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'desktop': desktop, 'filename': filename, 'quit_exit_status': exit_status,
                          'fresh_original_process': True, 'original_save_bytes_preserved': True,
                          'matched_authoring': [row['id'] for row in prefix] + list(AUTHOR_STEPS), 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact named save and cold Load')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact named save algorithm differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-workshop-named-save-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact named save adapter changed during recording')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
