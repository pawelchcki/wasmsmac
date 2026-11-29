#!/usr/bin/env python3
"""Trace original compact City Change Help into the focused Workshop design."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_datalinks_compact_sweep_original as datalinks
from ui import crossfire_ingame_menu_viewport_original as menu
from ui import crossfire_workshop_named_done_cancel_original as named
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-workshop-context-help.json'
AUTHORED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json'
ALGORITHM = 'ui.crossfire_workshop_context_help.v1'
COMPACT, PAINT, ADAPTER = named.COMPACT, named.PAINT, named.FUNDED_ADAPTER
PUBLISH_STEPS = ('done-editor', 'done-typed', 'done-named', 'publish')
PREPARE_STEPS = (*PUBLISH_STEPS, 'cancel-city-tour', 'cancel-city', 'published-offers', 'published-focus')
COLONY_TITLE_SHAPE = 'ff793445ab258abd795fa98031a9b442cbc0a84a4a0d027a88832566f9e9c534'


def fingerprint():
    digest = sha256(named.fingerprint().encode() + COMPACT.fingerprint().encode())
    for path in (Path(__file__), CASES, AUTHORED, Path(datalinks.__file__), Path(menu.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def reference(spec):
    suite = read_json(named.CASES)
    record = read_json(AUTHORED)
    output, = validate_observations(record, suite).values()
    authored = suite['cases'][0]['input']
    if (record['repeat'] != 2 or spec['fixture'] != authored['fixture']
            or spec['name'] != authored['name'] or spec['matched_route'] != list(PREPARE_STEPS)):
        raise ProtocolError('Original compact Workshop context Help requires the frozen Ray Scout route')
    fixture, prefix, earlier, _ = named.reference(authored)
    metadata = record['reference']
    for key in ('gaian_source', 'assets_sha256', 'engine_version', 'executable_sha256', 'map_sha256'):
        if metadata[key] != earlier[key]:
            raise ProtocolError(f'Original compact Workshop context Help source differs on {key}')
    return fixture, prefix, metadata, authored, {point['id']: point for point in output['trace']}


def prepare_city_picker(driver, vision, directory, fixture, prefix, source, prior):
    trace = named.prepare_draft(driver, vision, directory, fixture, prefix)
    state = trace[-1]['native']
    stock = ADAPTER.map_state(state)
    published = ADAPTER.map_state(prior['publish']['native'])
    definitions = {step['id']: step for step in source['steps']}
    for identity in PREPARE_STEPS:
        step = dict(definitions[identity], published=identity not in PUBLISH_STEPS[:-1])
        named.perform(driver, step, state, fixture, source['name'])
        point = COMPACT.settle(
            driver, vision, directory / 'paired-setup' / f'{identity}.png',
            lambda image: named.observe(driver, image, vision, step, source, stock, published)
        )
        state = point['native']
        expected = prior[identity]['native']
        if identity in ('cancel-city-tour', 'cancel-city'):
            expected = dict(expected, prototypes=published['prototypes'])
        if state != expected:
            raise ProtocolError(f'Original compact Workshop context Help preparation differs at {identity}')
    return point


def inspection_paint(driver, image, vision, step):
    paint = ADAPTER.workshop_paint(driver, image, vision)
    custom = step['design'] == 'ray'
    name = 'RAY SCOUT' if custom else 'SCOUT PATROL'
    cost = 16 if custom else 8
    selected, = [row for row in paint['roster'] if row['selected']]
    if (paint['preview'] != {'preview_name': name, 'cost_minerals': cost, 'prototype_status_visible': custom}
            or selected['column'] != 5 or not selected['occupied']
            or selected['label'] != ('3. RAY' if custom else '* SCOUT')):
        raise COMPACT.VisionError('Waiting for original Workshop context Help selection and title')
    text, light = {PAINT.TEXT}, {PAINT.LIGHT}
    value = ADAPTER.glyph(image, vision, 'inspected-weapon-name', (137, 162, 231, 176), light, 'weapon-slot')
    if value['label'] == 'HANG WEAPONS':
        value['label'] = 'HAND WEAPONS'
    if value['label'] != ('LASER' if custom else 'HAND WEAPONS'):
        raise COMPACT.VisionError('Original contextual Workshop weapon does not match its native recipe')
    paint['elements'].extend((
        value,
        ADAPTER.glyph(image, vision, 'inspected-weapon-strength', (137, 176, 231, 188), text, 'weapon-slot',
                      'WEAPON 2' if custom else 'WEAPON 1'),
        ADAPTER.glyph(image, vision, 'inspected-chassis-name', (137, 68, 232, 82), light, 'chassis', 'INFANTRY'),
        ADAPTER.glyph(image, vision, 'inspected-reactor-power', (560, 80, 665, 94), text, 'reactor', 'POWER 1'),
        ADAPTER.glyph(image, vision, 'inspecting-context', (271, 484, 531, 505), text, 'footer',
                      'DESIGN' if custom else 'EXAMINING BASIC UNIT'),
    ))
    if custom:
        paint['elements'].extend((
            ADAPTER.glyph(image, vision, 'inspecting-previous', (270, 462, 533, 480), text, 'footer',
                          'EXAMINING PREVIOUS'),
            ADAPTER.glyph(image, vision, 'prototype-complete', (315, 74, 491, 90), text, 'preview',
                          'PROTOTYPE COMPLETE'),
        ))
    return paint


def weapon_paint(image, vision, step):
    reader = PAINT.Painter(image, vision)
    ADAPTER.roster.presets_and_footer(reader)
    roster = ADAPTER.roster.roster(reader)
    if [row['column'] for row in roster if row['selected']] != [5]:
        raise COMPACT.VisionError('Waiting for original Workshop roster below its Weapon picker')

    lower = step['scroll'] == 'down'
    names = {(2, 2) if lower else (3, 2): ('COLONY MODULE', 'EQUIPMENT 10')}
    if not lower:
        names.update({(0, 0): ('HAND WEAPONS', 'WEAPON 1'), (0, 1): ('LASER', 'WEAPON 2')})
    selected = []
    for row in range(4):
        for column in range(5):
            x, y = 130 + 108 * column, 4 + 94 * row
            identity = f'weapon-{row}-{column}'
            key = (row, column)
            known = names.get(key)
            title = (x + 4, y + 2, x + 103, y + 20)
            active = image.getpixel((x + 9, y + 16)) in PAINT.HIGHLIGHT
            if active:
                selected.append([row, column])
            if (PAINT.LIGHT in image.crop(title).getdata()) != bool(known):
                raise COMPACT.VisionError(f'Original contextual Weapon picker title visibility differs at {identity}')
            reader.panel(identity, known[0] if known else None, (x, y, x + 107, y + 92),
                         row=row, column=column, selected=active, title_visible=known is not None,
                         clipped=row == 3)
            icon = (x + 7, y + 20, x + 100, y + 77)
            if known:
                label = weapon_title(image, vision, identity, title, known[0])
                reader.elements.extend((
                    label,
                    ADAPTER.glyph(image, vision, f'{identity}-value', (x + 3, y + 75, x + 103, y + 91),
                                  {PAINT.TEXT}, identity, known[1]),
                ))
                reader.art(f'{identity}-icon', known[0], icon, identity)
            else:
                reader.add(f'{identity}-silhouette', 'image', None, icon, {PAINT.BLUE_ART},
                           'painted-silhouette', identity)
    highlight = [[0, 1]] if step['scroll'] == 'initial' else []
    if selected != highlight:
        raise COMPACT.VisionError('Original contextual Weapon selection differs after scrolling')
    track = (682, 18, 713, 338)
    scrollbar = bounds(image, track, {(28, 80, 99)})
    reader.elements.append(element('weapon-scrollbar', 'scrollbar', 'Weapon picker scroll', scrollbar,
                                   'painted-frame'))
    for identity, role, label, area in (
        ('weapon-scroll-up', 'button', 'Previous weapon row', (686, 25, 706, 43)),
        ('weapon-scroll-thumb', 'scroll-thumb', 'Weapon picker scroll position', (686, 47, 707, 305)),
        ('weapon-scroll-down', 'button', 'Next weapon row', (686, 309, 706, 332)),
    ):
        reader.add(identity, role, label, area, {PAINT.DARK_TEXT}, 'painted-control', 'weapon-scrollbar')
    thumb = reader.elements[-2]['bounds']
    if thumb[1] != (129 if lower else 49):
        raise COMPACT.VisionError('Original contextual Weapon scrollbar thumb has not settled')
    return {'elements': reader.elements, 'roster': roster, 'highlighted_weapon_cells': selected}


def weapon_title(image, vision, identity, area, expected):
    if expected == 'COLONY MODULE':
        measured, signature = menu.glyph(image, area, {PAINT.LIGHT})
        if signature != COLONY_TITLE_SHAPE:
            raise COMPACT.VisionError('Original contextual Colony Module title glyphs differ')
        return element(f'{identity}-title', 'text', expected, measured, 'glyph-pixels', identity)
    label = ADAPTER.glyph(image, vision, f'{identity}-title', area, {PAINT.LIGHT}, identity)
    if label['label'] == 'HANG WEAPONS':
        label['label'] = 'HAND WEAPONS'
    if label['label'] != expected:
        raise COMPACT.VisionError(f'Original contextual Weapon picker title differs at {identity}')
    return label


def observe(driver, image, vision, step, spec, before, design):
    native = ADAPTER.read_native(driver)
    view = step['view']
    opened = view in ('workshop', 'weapon')
    modal = {'workshop': 1, 'weapon': 2, 'picker': 1}.get(view, 0)
    if (native['workshop_open'], native['modal_state']) != (opened, modal):
        raise COMPACT.VisionError(f'Waiting for original contextual Workshop view at {step["id"]}')
    draft = design[step['design']] if opened else None
    if native != dict(before, workshop_open=opened, modal_state=modal, draft=draft):
        raise ProtocolError(f'Original contextual Workshop has an unexpected native difference at {step["id"]}')
    links = datalinks.native_view(driver)
    if links['visible']:
        raise ProtocolError('Original scoped production Help unexpectedly opens Datalinks')
    city = named.compact.registered_city(driver, view)
    if view == 'workshop':
        paint = inspection_paint(driver, image, vision, step)
    elif view == 'weapon':
        paint = weapon_paint(image, vision, step)
    elif view == 'picker':
        paint = named.production_paint(image, vision, city['picker'], dict(step, published=True), spec['name'])
    elif view == 'city':
        paint = ADAPTER.city_paint(image, vision, 'COLONY POD')
    else:
        paint = named.WORKSHOP.layout.read_map(image, vision, 2101)
    return {'id': step['id'], 'native': native,
            'presentation': {key: city[key] for key in ('city_visible', 'picker_visible')},
            'datalinks_visible': links['visible'],
            'paint': dict(paint, space=PAINT.spatial.VIEWPORT_SPACE, size=list(image.size))}


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, metadata, source, prior = reference(spec)
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact Workshop context Help requires the declared viewport')
        faction, map_digest = named.prepare_source(driver, metadata)
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        first = prepare_city_picker(driver, vision, directory, fixture, prefix, source, prior)
        before = first['native']
        trace = [dict(first, id='ray-focused', datalinks_visible=datalinks.native_view(driver)['visible'])]
        ray = prior['published-select-roster']['native']['draft']
        design = {'ray': ray, 'scout': dict(ray, slot=2, weapon_id=0, custom_name='')}
        for step in spec['steps']:
            ADAPTER.perform(driver, step, trace[-1]['native'], fixture)
            time.sleep(.65)
            if hover := step.get('hover'):
                PAINT.action(driver, ['move', *hover])
            else:
                named.compact.park_pointer(driver, fixture)
            point = COMPACT.settle(
                driver, vision, directory / f'{step["id"]}.png',
                lambda image: observe(driver, image, vision, step, spec, before, design)
            )
            trace.append(point)
        if COMPACT.small.device(driver) != desktop:
            raise ProtocolError('Original compact Workshop context Help changed the physical viewport')
        reference_metadata = dict(driver.metadata, contract=ALGORITHM, map_sha256=map_digest, gaian_source=faction,
                                  author_reference_sha256=sha256(AUTHORED.read_bytes()).hexdigest(),
                                  ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return reference_metadata, {'desktop': desktop, 'matched_route': list(PREPARE_STEPS), 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact Workshop context Help')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact Workshop context Help algorithm differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-workshop-context-help-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact Workshop context Help adapter changed during recording')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
