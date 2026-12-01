#!/usr/bin/env python3
"""Observe the original compact Classic turn after recovering Unity minerals."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_mineral_cache_viewport_original as cache
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-mineral-completion-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-mineral-cache-viewport.json'
CLASSIC, startup, native, travel = cache.CLASSIC, cache.startup, cache.native, cache.travel
Paint, paint, hud, editor = cache.Paint, cache.paint, cache.hud, cache.editor
SCOUT_TILE, SCOUT_SLOT = cache.BUNKER, 9
TRACKED_TILES = (*cache.TRACKED, (28, 22), (26, 14), (27, 17))


def fingerprint():
    digest = sha256(cache.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def pending_map(image, ocr):
    location = cache.restored_map(image, ocr)
    p = Paint(image, ocr)
    travel.end_button(p)
    return {**location, 'elements': location['elements'] + p.elements}


def incoming(image, ocr, close_selected, energy=91):
    p = Paint(image, ocr)
    p.frame('call', 'Incoming Gaian communication', (142, 66, 658, 367), colors={editor.OUTLINE})
    p.text('caller', 'COMMUNICATIONS OFFICER', (274, 72, 527, 94), parent='call')
    p.frame('portrait', 'Gaian caller portrait pane', (148, 96, 283, 263), 'call', {editor.OUTLINE})
    p.frame('body', 'Incoming message', (283, 99, 651, 146), 'call', {editor.OUTLINE})
    p.lines('Incoming channel', (285, 100, 638, 139), 2, 'body', {0: 'LADY DEIRDRE OF THE GAIANS ON CHANNEL 6'})
    for index, (key, label, top, right) in enumerate((
        ('yes', 'YES, SWITCH TO MAIN VIEWSCREEN.', 265, 466),
        ('close', 'NO, CLOSE THE CHANNEL.', 287, 410),
        ('profile', 'DISPLAY FACTION LEADER PROFILE.', 309, 457),
    )):
        p.option(key, label, (151, top, 647, top + 23), index == int(close_selected), 'call', label_right=right)
    p.button('ok', 'OK', (149, 335, 649, 363), 'call')
    p.text('year', 'MISSION YEAR 2170', (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text('energy', f'ENERGY: {energy}', (560, 573, 675, 589), hud.TEAL_TEXT,
           alternates=(f'ENEROY: {energy}',))
    return {**p.location(), 'channel': 6, 'selected': 'close' if close_selected else 'yes'}


def hostile(image, ocr, energy=91):
    p = Paint(image, ocr)
    p.frame('message', 'Gaian hostility notice', (144, 86, 655, 314), colors={editor.OUTLINE})
    p.text('title', 'GAIANS - OBSTINATE', (302, 91, 493, 114), parent='message')
    p.frame('portrait', 'Gaian portrait pane', (148, 116, 284, 282), 'message', {editor.OUTLINE})
    p.frame('body', 'Gaian message pane', (283, 117, 653, 199), 'message', {editor.OUTLINE})
    p.lines('Gaian message', (284, 121, 643, 195), 4, 'body',
            {0: 'NOTHING PERSONAL', 1: 'CRUSH YOUR', 2: 'PLEASURE FROM'})
    p.button('ok', 'OK', (149, 285, 649, 313), 'message')
    p.text('year', 'MISSION YEAR 2170', (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text('energy', f'ENERGY: {energy}', (560, 573, 675, 589), hud.TEAL_TEXT,
           alternates=(f'ENEROY: {energy}',))
    return p.location()


def hints(image, ocr):
    p = Paint(image, ocr)
    p.frame('hint-heading', 'Original general hints heading outline', (11, 236, 438, 267), colors={editor.OUTLINE})
    p.text('hint-title', 'SOME GENERAL HINTS', (128, 247, 319, 265), parent='hint-heading')
    p.frame('hint-body', 'Original general hints body', (18, 266, 431, 554), colors={editor.OUTLINE})
    p.lines('General hints', (20, 270, 423, 550), 12, 'hint-body',
            {0: 'HIGH DEFENSIVE RATINGS', 4: 'EXPLORE THE PLANET', 7: 'BUILDING NEW BASES',
             9: 'BUILDING FARMS AND ROADS'})
    p.button('close-hints', 'CLOSE', (20, 553, 428, 581))
    return p.location()


def scout_map(image, ocr):
    p = Paint(image, ocr)
    travel.campaign(p, 2170)
    travel.end_button(p)
    p.frame('unit-pane', 'Selected-unit pane', (4, 400, 138, 596), colors={hud.GREEN_OUTLINE})
    p.frame('tile-pane', 'Selected map tile pane', (138, 400, 242, 533), colors={hud.GREEN_OUTLINE})
    p.frame('stack', 'Original tile occupants', (138, 533, 546, 596), colors={hud.GREEN_OUTLINE})
    for key, label, bounds in (
        ('unit', 'SCOUT PATROL', (35, 469, 108, 486)),
        ('home', 'BUNKER 118', (11, 505, 91, 516)),
        ('moves', 'MOVES: 1', (11, 517, 91, 528)),
        ('orders', 'NO ORDERS', (11, 528, 95, 540)),
    ):
        p.text(key, label, bounds, hud.GREEN_TEXT, 'unit-pane')
    seen = paint.text(image, (195, 512, 232, 528), hud.GREEN_TEXT, ocr, compact=True)
    if seen != '(30,20)':
        raise VisionError(f'Original selected Scout tile reads {seen!r}')
    p.text('tile', '(30,20)', (190, 511, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    p.text('elevation', 'ELEV: 430M', (140, 450, 232, 468), hud.GREEN_TEXT, 'tile-pane')
    p.text('terrain', 'FLAT & ARID', (140, 465, 235, 480), hud.GREEN_TEXT, 'tile-pane')
    p.add('base-card', 'image', 'Bunker 118 tile card imagery', (143, 539, 208, 587),
          {(226, 203, 176)}, 'painted-glyphs', 'stack')
    p.add('scout-card', 'selection', 'New Scout Patrol tile card', (209, 539, 274, 587),
          {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    p.add('scout-card-markings', 'image', 'New Scout Patrol card markings', (209, 539, 274, 587),
          {cache.explore.SPRITE_WHITE}, 'painted-glyphs', 'scout-card')
    p.text('base-caption', 'BUNKER 118', (395, 228, 473, 242), cache.explore.TITLE_INK)
    p.add('next-caption', 'text', 'Governor Colony Pod map caption', (375, 242, 488, 259),
          {cache.explore.TITLE_INK}, 'glyph-pixels')
    p.frame('status-pane', 'Original central status pane', (265, 413, 502, 510), colors={hud.GREEN_OUTLINE})
    p.text('build-line1', 'GOVERNOR OF BUNKER 118 BUILDS SCOUT', (289, 417, 499, 431), (60, 148, 124), 'status-pane')
    p.text('build-line2', 'PATROL.', (290, 432, 345, 445), (60, 148, 124), 'status-pane')
    return {**p.location(), 'tile_xy': list(SCOUT_TILE), 'completed_production': 'Scout Patrol'}


def city_view(image, ocr):
    p = Paint(image, ocr)
    for key, label, box in (
        ('city-title', 'City title panel', (255, 400, 543, 454)),
        ('facilities', 'Facilities pane', (598, 29, 737, 258)),
        ('resources', 'Resource flows', (203, 257, 737, 328)),
        ('production', 'Production pane', (3, 398, 138, 594)),
        ('queue', 'Production queue', (138, 401, 242, 591)),
        ('inhabitants', 'Inhabitants pane', (255, 452, 539, 516)),
        ('support', 'Forces Supported pane', (551, 396, 799, 596)),
        ('city-units', 'Units present pane', (243, 530, 542, 594)),
        ('central-view', 'City central view', (198, 29, 600, 258)),
    ):
        p.frame(key, label, box)
    p.text('city-name', 'BUNKER 118', (307, 416, 495, 453), cache.explore.TITLE_INK, 'city-title')
    p.text('project', 'COLONY POD', (15, 467, 129, 491), cache.city.controls.DARK_TEXT, 'production')
    p.button('close-city', 'OK', (408, 352, 590, 375), 'city-title')
    p.button('rename', 'RENAME', (225, 352, 408, 375), 'city-title')
    p.button('change', 'CHANGE', (136, 545, 239, 567), 'queue')
    p.text('turn-forecast', 'TURNS: 13', (18, 558, 120, 581), (68, 100, 160), 'production')
    p.text('mineral-intake', '002 - 000', (341, 286, 398, 302), (144, 184, 228), 'resources')
    p.text('mineral-surplus', '+002', (609, 288, 651, 301), (176, 212, 235), 'resources',
           alternates=(':+002',))
    queue_rows = [paint.bounds(image, (145, top, 236, top + 10), {(36, 91, 110)})
                  for top in range(436, 521, 12)]
    measure = cache.city.controls.Painter(image, ocr)
    for index, label in enumerate(cache.city.TAB_LABELS):
        x = 204 + 130 * index
        selected = image.getpixel((x + 6, 244)) in cache.city.original_city.city.SELECTED_TAB
        if selected != (index == 0):
            raise VisionError(f'Original post-completion city has the wrong {label} tab focus')
        cache.city.control(measure, f'{label.lower()}-tab', label, (x, 232, x + 130, 256),
                           (x + 17, 235, x + 113, 252), selected)
    return {**p.location(), 'elements': p.elements + measure.elements, 'selected_tab': 'RESOURCE',
            'production_forecast': 13, 'queue_rows': queue_rows}


def result_worlds(start):
    rivals = deepcopy(start)
    rivals['bases'][1]['minerals'] = 2
    rivals['bases'][4].update(minerals=2, project=0, project_name='Colony Pod')
    rivals['bases'][5].update(project=0, project_name='Colony Pod')
    rivals['units'][5].update(x=27, y=17, moves_spent=9, tile_offset_bytes=native.tile_offset(27, 17, 48, 48))
    rivals['focus_tiles'][2]['has_unit'] = False
    settled = deepcopy(rivals)
    settled['bases'][0]['minerals'] = 25
    settled['bases'][2]['minerals'] = 7
    settled['bases'][cache.BUNKER_SLOT].update(minerals=1, project=0, project_name='Colony Pod',
                                             supported_unit_slots=[2, SCOUT_SLOT])
    settled['units'][2]['moves_spent'] = 0
    for slot in (3, 4):
        settled['units'][slot].update(moves_spent=3, order=2)
    scout = {'slot': SCOUT_SLOT, 'owner': 5, 'prototype_name': 'Scout Patrol', 'design': 2, 'home_slot': 3,
             'damage': 0, 'order': 0, 'moves_spent': 0, 'x': SCOUT_TILE[0], 'y': SCOUT_TILE[1],
             'tile_offset_bytes': native.tile_offset(*SCOUT_TILE, 48, 48)}
    settled['units'].append(scout)
    settled['players'][4]['unit_slots'].append(SCOUT_SLOT)
    return rivals, settled


def route(driver, ocr, folder, prior, spec):
    initial = prior['world']
    rivals, settled = result_worlds(initial)
    trace = []

    def observe(stage, renderer, *args, expected=initial):
        view = startup.settled(driver, ocr, folder, stage, renderer, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
        if world != expected:
            raise ProtocolError(f'Original mineral funding world differs at {stage}')
        waypoints, tiles = travel.native_observe(driver, world, TRACKED_TILES)
        flags = cache.explore.exploration_flags(driver, world)
        with closing(native.ClassicMemory(driver)) as memory:
            base = memory.image(native.BASE_TABLE + cache.BUNKER_SLOT * native.BASE_STRIDE, native.BASE_STRIDE)
            actors = b''.join(memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
                              for slot in range(len(world['units'])))
        (folder / f'{stage}-private-base-record.bin').write_bytes(base)
        (folder / f'{stage}-private-actors.bin').write_bytes(actors)
        trace.append({'id': stage, 'locations': view, 'world': world, 'tiles': tiles, 'waypoints': waypoints,
                      'exploration_flags': flags})
        return view

    def click(layout, key):
        element, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, element['bounds'])

    ready = observe('funded-project-before-turn', pending_map)
    if ready['elements'][:-2] != prior['locations']['elements']:
        raise ProtocolError('Original mineral funding starts from a different compact map')
    click(ready, 'turn-complete')
    warning = observe('end-turn-warning', travel.warning, False)
    click(warning, 'yes')
    confirmed = observe('end-turn-confirmation', travel.warning, True)
    seed = spec['rng_seed_before_end_turn']
    receipt = travel.seed_before_turn(driver, folder, seed)
    click(confirmed, 'ok')
    call = observe('gaian-incoming', incoming, False, expected=rivals)
    click(call, 'close')
    call = observe('gaian-close-focused', incoming, True, expected=rivals)
    click(call, 'ok')
    notice = observe('gaian-hostility-notice', hostile, expected=rivals)
    click(notice, 'ok')
    guide = observe('new-scout-hints', hints, expected=settled)
    click(guide, 'close-hints')
    observe('new-scout-selected', scout_map, expected=settled)
    point = spec['completed_city_point']
    CLASSIC.saved.first.press(driver, [{'double': point}])
    observe('bunker-next-project', city_view, expected=settled)
    trace[-1]['input_viewport_point'] = point
    return trace, {'seed': seed, 'checkpoint': 'end-turn-confirmation', 'readback': receipt}


def capture(args, folder, spec):
    source, compact, follow = (folder / name for name in ('source', 'compact', 'follow'))
    for path in (source, compact, follow):
        path.mkdir()
    prefix, = validate_observations(read_json(PREFIX), read_json(cache.CASES)).values()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, saved, count, source_meta = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original mineral-completion save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, compact)
        before, original_seed = cache.route(driver, ocr, compact, saved[-1]['world'], spec)
        if before != prefix['trace'] or original_seed != prefix['rng_fixture']:
            raise ProtocolError('Original mineral-completion prefix differs from the frozen cache')
        trace, seed = route(driver, ocr, follow, before[-1], spec)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original mineral-completion changed the private save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': cache.explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(saved),
                   'executable_sha256': source_meta['executable_sha256'], 'bytes_preserved': True,
                   'cache_checkpoints': len(before), 'cache_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
                   'cache_rng_fixture': original_seed},
        'rng_fixture': seed, 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the original compact Classic mineral-funded Scout case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-mineral-completion-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original mineral-completion recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
