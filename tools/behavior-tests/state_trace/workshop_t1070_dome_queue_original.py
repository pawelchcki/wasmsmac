#!/usr/bin/env python3
"""Measure an original Habitation Dome queue choice using a read-only TRACE1070."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from state_trace import workshop_t810_aerospace_production_original as known
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-queue.json'
DOCUMENT = HERE / 'workshop-t1070-dome-queue-contract.md'
TERMINAL_FACTS = 'wasmsmac-habitation-dome-1070-safe-facts-dec01.json'
GUEST = Path('/tmp/smac-ui-2xf1a8ht/game/saves')
TURN, CITY, DOME, INDEX, SIZE, SITE = 1071, 38, 25, 18, [1024, 768], [0, 38]
INSTALLED = [1, 3, 4, 6, 7, 24, 29]
NAME = 'Habitation Dome'
original, prior, replay, campaign, paint = known.original, known.prior, known.replay, known.campaign, known.paint
city, picker, former, glyph = known.city, known.picker, known.former, known.glyph


def require(condition, detail):
    if not condition:
        raise ProtocolError(detail)


def fingerprint():
    digest = sha256(known.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    save = spec['save']
    require((save['name'], save['native_turn'], spec['capital_slot'], spec['capital_tile'],
             spec['habitation_dome_facility'], spec['ordinary_turn_advances']) == ('TRACE1070.SAV', TURN, CITY, SITE, DOME, 1),
            'Original read-only capital fixture differs from the declared choice')
    source = replay.private_source(folder / 'saves' / save['name'], save['sha256'])
    session, receipt, facts = (read_json(replay.private_source(folder / name, spec[key])) for name, key in (
        ('session.private.json', 'session_sha256'), ('save-1070.private.json', 'save_receipt_sha256'),
        (TERMINAL_FACTS, 'observation_facts_sha256')))
    require(source.stat().st_size == save['byte_count'] and session['seed'] == 1 and session['viewport'] == SIZE and
            all(receipt[key] == save[key] for key in ('sha256', 'byte_count', 'native_turn')) and facts['native_turn'] == TURN,
            'Original read-only TRACE1070 provenance differs')
    return source, session, facts


def verify_wine_mapping(driver, source, spec):
    hidden = (
        '/tmp/wasmsmac-longitudinal-original-ai-dec01-private',
        '/dev/shm/f/smac-ui-0vl8h8vt',
        '/tmp/wasmsmac-workshop-original-dec02-t950-borehole-worktree',
    )
    exposed = GUEST / source.name
    require(all(not Path(path).exists() for path in hidden) and not (GUEST.parent / 'terranx.exe').exists(), 'An older original tree is visible')
    require(exposed.samefile(source) and not os.access(source, os.W_OK) and not os.access(GUEST, os.W_OK) and
            source.stat().st_mode & 0o777 == 0o400, 'Original embedded guest must resolve to a protected input')
    drive = driver.work / 'prefix/dosdevices/z:'
    require((drive / GUEST.relative_to('/')).samefile(GUEST), 'Wine Z resolves outside the isolated guest')
    path = 'Z:' + str(exposed).replace('/', '\\')
    foreign = 'Z:' + str(GUEST.parent / 'terranx.exe').replace('/', '\\')
    code = (f"from pathlib import Path; import hashlib; p=Path({path!r}); print(hashlib.sha256(p.read_bytes()).hexdigest()); "
            f"print(Path({foreign!r}).exists()); print([f.name for f in p.parent.iterdir()])")
    python = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']) / 'python.exe'
    output = subprocess.check_output([str(driver.wine), str(python), '-c', code], env=driver.env, stderr=driver.log,
                                     text=True, timeout=30).splitlines()
    require(output == [spec['save']['sha256'], 'False', "['TRACE1070.SAV']"], 'Actual Wine guest is not the protected input-only directory')
    return {'native_wine_source_sha256': output[0], 'source_read_only': True, 'older_original_trees_hidden': True}


def protect_saves(driver, source):
    local = driver.work / 'game/saves'
    local.mkdir(mode=0o700, exist_ok=True)
    require(not list(local.iterdir()), 'Fresh original has existing saves')
    slot = local / source.name
    slot.symlink_to(source)
    local.chmod(0o500)
    require(slot.samefile(source) and not os.access(slot, os.W_OK) and not os.access(local, os.W_OK), 'Fresh original saves are writable')
    return local


def click_object(driver, items, label, xy):
    row, = (item for item in items if item['id'] == label)
    l, t, r, b = row['bounds']
    x, y = xy
    require(l <= x < r and t <= y < b, f'Measured original {label} does not contain its input')
    driver.click(x, y)
    return {'control': label, 'click_viewport_point': [x, y]}


def load_read_only(driver, vision, path, source):
    fresh = path / 'fresh-original-map.png'
    original.stable(driver, vision, fresh, 45, 1)
    before = replay.screenshot(fresh, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = path / 'load-open.png'
    persistence = prior.persistence
    persistence.wait_text(driver, vision, frame, persistence.TITLE_BOX, 'LOAD')
    driver.snapshot(frame)
    image = replay.screenshot(frame, vision)
    file_area = (382, 211, 479, 222)
    row = paint.bounds(image, (355, 205, 665, 227), paint.SELECTED_FILL)
    selected_input = click_object(driver, [{'id': 'file-row', 'bounds': row}], 'file-row', (425, 216))
    frame = path / 'load-selected.png'
    driver.snapshot(frame)
    image = replay.screenshot(frame, vision)
    ink = paint.NAVY
    filename = paint.bounds(image, file_area, {ink})
    entry = paint.bounds(image, (366, 481, 462, 492), {ink})
    left, right = (image.crop(tuple(area)) for area in (filename, entry))
    require(image.getpixel((650, 215)) in paint.SELECTED_FILL and left.size == right.size and
            all((a == ink) == (b == ink) for a, b in zip(left.getdata(), right.getdata(), strict=True)),
            'Original read-only selector did not focus the exact visible sole filename')
    controls = [
        paint.element('selector', 'dialog', 'Load', paint.shell(image, before, (327, 131, 703, 565)), 'painted-composite-difference'),
        glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD', 'selector'),
        paint.element('file-row', 'option', source.name, row, 'painted-highlight', 'selector', selected=True),
        paint.element('filename', 'text', source.name, filename, 'glyph-pixels', 'file-row'),
        paint.element('input-field-text', 'text', source.name, entry, 'glyph-pixels', 'selector'),
        *paint.buttons(image, vision.vision, False),
    ]
    click = click_object(driver, controls, 'ok', (438, 512))
    summary = path / 'load-summary.png'
    persistence.wait_text(driver, vision, summary, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    elements = paint.locate(replay.screenshot(summary, vision), before, 'load-summary', vision.vision)['elements']
    require(next(row['label'] for row in elements if row['id'] == 'mission-year') == 'MISSION YEAR 3171'
            and original.native(driver)['turn'] == TURN, 'Original read-only Load summary date differs')
    element, = (row for row in elements if row['id'] == 'ok')
    l, t, r, b = element['bounds']
    confirmed = click_object(driver, elements, 'ok', ((l + r) // 2, (t + b) // 2))
    original.stable(driver, vision, path / 'reloaded-map.png', 45, TURN)
    return {'selector': {'viewport_size': SIZE, 'locations': prior.location_set(controls),
                         'focus_input': selected_input, 'input': click},
            'summary': {'viewport_size': SIZE, 'locations': prior.location_set(elements), 'input': confirmed},
            'filename': source.name}


def capital_native(driver):
    facility = known.facility
    production = facility.production
    with closing(original.NativeMemory(driver)) as memory:
        address = production.BASE_TABLE + CITY * production.BASE_STRIDE
        name = memory.text(memory.address(address + picker.anchors.BASE_NAME_OFFSET))
        bits = memory.read(memory.address(address + facility.FACILITY_OFFSET), facility.FACILITY_LENGTH)
        minerals = {key: memory.image_word(address + city.growth.RESOURCE_FIELDS[key], signed=True)
                    for key in ('mineral_intake', 'mineral_intake_2', 'mineral_surplus', 'minerals_stored')}
    return {'name': name, 'installed': [key for key in range(1, 70) if bits[key // 8] & (1 << key % 8)],
            'minerals': minerals}


def native_picker(driver):
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1 or
                memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original chooser is hidden')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + CITY * picker.anchors.BASE_RECORD_BYTES)
        require((owner, active, cols, rows, width, height, count, first, visible) == (1, address, 5, 4, 135, 108, 27, 5, 20),
                'Original chooser native identity or page differs')
        lists = [former.read_catalogue_list(memory, root + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
    result = [{'id': i, 'label': label, 'details': [turns, explanation]}
              for (i, label), (_, turns), (_, explanation) in zip(*lists, strict=True)]
    return {'selected': selected, 'first': first, 'visible': visible, 'options': result}


def city_view(image, vision, queued):
    text = (16, 228, 0)
    mineral = (144, 184, 228)
    pale = (176, 212, 235) if queued else (232, 212, 140)
    items = [
        glyph(image, vision, 'city-title', (330, 584, 695, 617), text, 'CHILDREN OF EARTH'),
        glyph(image, vision, 'mineral-label', (344, 350, 419, 369), mineral, 'MINERALS'),
        glyph(image, vision, 'mineral-intake', (451, 352, 512, 366), mineral, '002 - 002', alternate='002-002'),
        glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367), pale, '+000'),
        glyph(image, vision, 'facility-list-title', (712, 98, 846, 120), (53, 61, 115), 'BASE FACILITIES'),
        paint.element('project-icon', 'image', NAME if queued else 'Stockpile Energy',
                      paint.bounds(image, (30, 589, 116, 639), {(232, 212, 140)}), 'painted-glyphs'),
        glyph(image, vision, 'project-name', (10, 638, 138, 656), (235, 235, 235), 'HABITATION DOME' if queued else 'STOCKPILE'),
    ]
    if queued:
        items.append(glyph(image, vision, 'project-estimate', (28, 726, 121, 743), (68, 100, 160), 'NO MINERALS'))
    else:
        items.append(glyph(image, vision, 'stockpile-name-continued', (10, 655, 138, 670), (235, 235, 235), 'ENERGY'))
        items.append(paint.element('stockpile-surplus-marker', 'text', '*',
                                   paint.bounds(image, (757, 351, 770, 367), {pale}), 'glyph-pixels', 'mineral-surplus'))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {'painted_production': {'project': NAME if queued else 'Stockpile Energy',
                                           'mineral_intake_minus_consumption': '002 - 002',
                                           'mineral_surplus': '+000' if queued else '+000*',
                                           'estimate_text': 'No Minerals' if queued else None}}


def picker_view(image, vision, driver, focused):
    state = native_picker(driver)
    expected = INDEX if focused else 24
    if state['selected'] != expected:
        raise VisionError('Original chooser focus has not settled')
    items = []
    for display, option in enumerate(state['options'][state['first']:state['first'] + state['visible']]):
        index = state['first'] + display
        area = city.naval.native_cell_region(display)
        x, y, right, _ = area
        identity = f'option-{index}'
        label = (x + 3, y + 5, right - 2, y + (35 if display in (0, 2, 11, 18) else 23))
        items.extend((
            paint.element(identity, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE), 'painted-frame',
                          native_id=option['id'], selected=index == expected),
            paint.element(identity + '-caption', 'text', option['label'],
                          paint.bounds(image, label, picker.TITLE_COLORS | {(218, 134, 119)}), 'native-text-and-glyphs', identity),
        ))
        for i, (start, end) in enumerate(((81, 94), (94, 107))):
            region = (x + 2, y + start, right - 2, y + end)
            items.append(paint.element(identity + f'-details-{i}', 'text', option['details'][i],
                                       paint.bounds(image, region, {picker.DETAIL_COLOR}), 'native-text-and-glyphs', identity))
    active = city.naval.native_cell_region(expected - state['first'])
    items.append(paint.element('focus-outline', 'selection-highlight', state['options'][expected]['label'],
                               paint.bounds(image, active, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{expected}'))
    for identity, face in picker.FOOTER:
        x, y, r, b = face
        items.extend(city.control(image, vision, identity, identity.upper(), face, (x + 5, y + 3, r - 5, b - 2)))
    for identity, area, color in (
            ('scroll-track', (860, 84, 891, 505), (28, 80, 99)), ('scroll-up', (865, 88, 887, 109), (53, 61, 115)),
            ('scroll-thumb', (865, 224, 887, 251), (53, 61, 115)), ('scroll-down', (865, 476, 887, 502), (53, 61, 115))):
        items.append(paint.element(identity, 'scrollbar' if identity == 'scroll-track' else 'button', None,
                                   paint.bounds(image, area, {color}), 'painted-control'))
    return items, {'picker': state}


def map_view(image, vision, year, queued):
    items, _ = former.earlier.probe.map_paint(image, vision, year)
    color = (16, 228, 0)
    project = '(HABITATION DOME)' if queued else '(STOCKPILE ENERGY)'
    items.extend((glyph(image, vision, 'map-capital-label', (469, 326, 586, 343), color, 'CHILDREN OF EARTH'),
                  glyph(image, vision, 'map-project-label', (467, 342, 588, 357), color, project, alternate=project.replace(')', '}'))))
    return items, {}


def notice_view(image, vision, phase):
    title, year = ('OPERATIONS DIRECTOR', TURN) if phase == 'space-elevator' else (
        ('CHIEF ECONOMIST', TURN) if phase == 'market' else ('PSYCH CHAPLAIN', TURN + 1))
    items = [
        paint.element('notice', 'dialog', title, paint.bounds(image, (168, 251, 856, 548), {(73, 108, 61)}), 'painted-outline'),
        glyph(image, vision, 'notice-title', (397, 260, 631, 282), paint.BLUE, title, 'notice'),
        paint.element('notice-image', 'image', None, paint.bounds(image, (177, 286, 378, 408), {(30, 53, 30)}),
                      'painted-frame', 'notice'),
    ]
    if phase == 'space-elevator':
        for identity, area, label in (
                ('quotation', (384, 289, 842, 311), 'IN ONE MOMENT, EARTH; IN THE NEXT, HEAVEN.'),
                ('attribution', (384, 329, 842, 351), '— ACADEMICIAN PROKHOR ZAKHAROV,'),
                ('quotation-source', (384, 349, 842, 371), '”FOR I HAVE TASTED THE FRUIT”'),
                ('project-complete', (384, 428, 846, 452), 'U.N. HEADQUARTERS (HIVE) BUILDS THE SPACE ELEVATOR.')):
            actual = paint.text(image, area, paint.BLUE, vision.vision)
            if identity in ('quotation', 'project-complete') and actual != label:
                raise VisionError(f'Original Space Elevator text differs: {actual}')
            items.append(paint.element(identity, 'text', actual, paint.bounds(image, area, {paint.BLUE}), 'glyph-pixels', 'notice'))
        items.extend(city.control(image, vision, 'ok', 'OK', (178, 459, 843, 486), (485, 462, 536, 480), parent='notice'))
    elif phase == 'market':
        for i, label in enumerate(('CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE',
                                  'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS',
                                  'BEFORE M.Y. 3191, WE WILL BE FORCE TO CAPITULATE!')):
            top = 289 + i * 20
            items.append(glyph(image, vision, f'market-line-{i}', (384, top, 846, top + 23), paint.BLUE, label, 'notice',
                               alternate=label.replace('FORCE TO', 'FORCED TO')))
        items.extend(city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (485, 422, 536, 441), parent='notice'))
    else:
        focus = phase == 'riot-proceed'
        items.extend((
            glyph(image, vision, 'riot-line', (384, 289, 846, 313), paint.BLUE,
                  'DRONE RIOTS AT CHILDREN OF EARTH! NON-ESSENTIAL BASE FUNCTIONS', 'notice'),
            glyph(image, vision, 'riot-continuation', (384, 311, 846, 332), paint.BLUE, 'SUSPENDED.', 'notice'),
        ))
        for identity, label, face, box, selected in (
                ('zoom', 'ZOOM TO BASE CONTROL', (178, 416, 843, 442), (183, 422, 426, 438), not focus),
                ('proceed', 'PROCEED', (178, 440, 843, 465), (183, 444, 264, 458), focus),
                ('no-popup', 'DON’T SHOW AS POPUP', (179, 469, 511, 494), (262, 473, 435, 492), None),
                ('ok', 'OK', (512, 469, 843, 494), (650, 473, 700, 492), None)):
            if selected is not None and (image.getpixel((799, box[1] + 6)) in city.locator.SELECTED) != selected:
                raise VisionError('Original Drone Riots selection has not settled')
            items.extend(city.control(image, vision, identity, label, face, box, parent='notice', selected=selected))
    return items, {'painted_notice': phase, 'notice_native_turn': year}


class DomeVision(campaign.CampaignVision):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.controller = None
        self.trace = []
        self.worlds = {}

    def observe(self, driver, phase, painter, turn=TURN, modal=0):
        path = self.path / f'{phase}.png'
        fault, previous = None, None
        deadline = time.monotonic() + 35
        time.sleep(.5)
        while time.monotonic() < deadline:
            driver.snapshot(path)
            try:
                image = replay.screenshot(path, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original Dome trace requires 1024×768')
                elements, extras = painter(image)
                raw = original.native(driver)
                world = former.free.source.accepted.source.support.original_world(driver, self.controller, raw)
                actual_modal = world['all_faction_diplomacy']['modal']
                if (raw['turn'], actual_modal) != (turn, modal):
                    raise VisionError(f'Original modal and native turn are {(actual_modal, raw["turn"])}')
                capital, = (row for row in raw['bases'] if row['owner'] == 1 and [row['x'], row['y']] == SITE)
                queue, = (row for row in world['queues'] if row['base_slot'] == CITY)
                camera = former.free.source.rover.map_camera.camera(driver)
                canvas = prior.location_set(elements)
                world_key = typed_digest(world)
                fields = {'id': phase, 'native_turn': raw['turn'], 'modal': actual_modal, 'capital': capital,
                          'queue': queue, 'capital_readback': capital_native(driver), 'all_faction_energy': city.energy.balances(driver),
                          'camera': camera, 'viewport_size': SIZE, 'locations': canvas, 'world': world_key, **extras}
                if phase in ('map-loaded', 'map-queued', 'next-year'):
                    fields['capital_viewport_point'] = known.flight.projection(SITE, camera, raw['map']['width'])
                if previous == fields:
                    self.worlds.setdefault(world_key, world)
                    campaign.write_json(self.path / f'{phase}.private.json', {'state': world, 'observation': fields})
                    self.trace.append(fields)
                    print(f'Observed original TRACE1070 {phase}', file=sys.stderr, flush=True)
                    return fields
                previous = fields
            except (ValueError, VisionError) as error:
                fault, previous = error, None
            time.sleep(.18)
        raise ProtocolError(f'Original TRACE1070 {phase} did not settle: {fault}')


def route(driver, vision):
    def point(label, painter, turn=TURN, modal=0):
        return vision.observe(driver, label, painter, turn, modal)

    def click(row, control, xy):
        row['input'] = click_object(driver, row['locations']['elements'], control, xy)

    current = point('map-loaded', lambda image: map_view(image, vision, 3171, False))
    xy = current['capital_viewport_point']
    require(xy == [528, 312], 'Original loaded map capital is outside its measured control point')
    driver.click(*xy)
    current['input'] = {'control': 'capital-map-tile', 'click_viewport_point': xy}
    current = point('capital-open', lambda image: city_view(image, vision, False))
    click(current, 'change', (187, 724))
    current = point('picker-open', lambda image: picker_view(image, vision, driver, False), modal=1)
    click(current, 'option-18', (648, 338))
    current = point('dome-focused', lambda image: picker_view(image, vision, driver, True), modal=1)
    click(current, 'ok', (561, 515))
    current = point('dome-queued', lambda image: city_view(image, vision, True))
    click(current, 'close-city', (648, 524))
    current = point('map-queued', lambda image: map_view(image, vision, 3171, True))
    click(current, 'turn-complete', (890, 583))
    current = point('space-elevator', lambda image: notice_view(image, vision, 'space-elevator'), modal=1)
    click(current, 'ok', (511, 472))
    current = point('market', lambda image: notice_view(image, vision, 'market'), modal=1)
    click(current, 'ok', (511, 432))
    current = point('riot', lambda image: notice_view(image, vision, 'riot'), turn=TURN + 1, modal=1)
    click(current, 'proceed', (221, 452))
    current = point('riot-proceed', lambda image: notice_view(image, vision, 'riot-proceed'), turn=TURN + 1, modal=1)
    click(current, 'ok', (676, 482))
    point('next-year', lambda image: map_view(image, vision, 3172, True), turn=TURN + 1)


def verify(trace, worlds, facts):
    points = {row['id']: row for row in trace}
    start = points['map-loaded']
    before = worlds[start['world']]
    base = start['capital']
    old = start['queue']
    expected = {**old, 'project': -DOME}
    require((base, old, start['native_turn']) == (facts['actual_original_city'], facts['actual_original_city_queue'], TURN),
            'Original read-only capital does not match the typed source availability')
    require((len(before['native']['units']), len(before['world_tiles']['tiles']), len(before['native']['players'])) ==
            (facts['total_units'], facts['total_tile_rows'], facts['total_faction_slots']), 'Original source all-world counts differ')
    opened, focused = (points[key]['picker'] for key in ('picker-open', 'dome-focused'))
    witness = facts['native_picker_projections']
    require(opened == {'selected': 24, 'first': 5, 'visible': 20, 'options': witness[0]['native_options']}
            and focused == {**opened, 'selected': INDEX}, 'Original loaded and primary Dome picker differ')
    require(focused['options'][INDEX] == {'id': DOME, 'label': NAME, 'details': ['-No Minerals-', 'Increase Population Limit']},
            'Original visible Dome offer differs')
    for row in trace:
        world = worlds[row['world']]
        capital = row['capital_readback']
        require(capital == {'name': 'Children of Earth', 'installed': INSTALLED,
                            'minerals': {'mineral_intake': 2, 'mineral_intake_2': 2, 'mineral_surplus': 0, 'minerals_stored': 0}}
                and row['all_faction_energy']['player:1'] == 0, 'Original capital stock, resources or facility read differs')
        require([player['id'] for player in world['native']['players']] == list(range(1, 8)), 'Original faction census differs')
        phase = row['id']
        if phase in ('map-loaded', 'capital-open', 'picker-open', 'dome-focused', 'dome-queued', 'map-queued'):
            changed = phase in ('dome-queued', 'map-queued')
            queues = [expected if entry['base_slot'] == CITY else entry for entry in before['queues']] if changed else before['queues']
            native = before['native']
            if changed:
                native = {**native, 'bases': [{**entry, 'project_id': -DOME} if entry['runtime_id'] == CITY else entry
                                              for entry in native['bases']]}
            wanted = {**before, 'native': native, 'queues': queues,
                      'all_faction_diplomacy': {**before['all_faction_diplomacy'], 'modal': row['modal']}}
            require(world == wanted and row['queue'] == (expected if changed else old) and row['all_faction_energy'] == start['all_faction_energy'],
                    f'Original same-year queue action changed another native field at {phase}')
        else:
            require(row['queue'] == expected and row['capital'] == {**base, 'project_id': -DOME,
                    'raw_nutrients': 66 if row['native_turn'] == TURN else 80}, f'Original first advance capital differs at {phase}')
    end = points['next-year']
    require(end['native_turn'] == TURN + 1 and end['modal'] == 0 and
            worlds[points['riot']['world']] == worlds[points['riot-proceed']['world']],
            'Original settled year or riot focus introduced a different result')
    return {'native_city_slot': CITY, 'tile': SITE, 'earlier_project': -69, 'queued_project': -25, 'population': 14,
            'observed_cost_text': '-No Minerals-', 'displayed_numeric_cost': None, 'displayed_turn_estimate': None,
            'mineral_stock_after_first_ordinary_advance': end['queue']['minerals'],
            'facility_installed_after_first_ordinary_advance': DOME in end['capital_readback']['installed'],
            'nutrient_stock_before': base['raw_nutrients'], 'nutrient_stock_after': end['capital']['raw_nutrients'],
            'settled_native_turn': end['native_turn']}


def capture(args, spec, directory):
    source, session, facts = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), DomeVision(directory)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = verify_wine_mapping(driver, source, spec)
        local = protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = load_read_only(driver, vision, directory, source)
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        route(driver, vision)
        outcome = verify(vision.trace, vision.worlds, facts)
        require(isolation == verify_wine_mapping(driver, source, spec) and list(local.iterdir()) == [local / source.name]
                and not os.access(local, os.W_OK) and campaign.digest(source) == spec['save']['sha256'],
                'Original protected save inventory changed during the trace')
        metadata = dict(driver.metadata, source_save_sha256=spec['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace, 'worlds': vision.worlds, 'outcome': outcome}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared original TRACE1070 Dome case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original TRACE1070 artifacts require owner-only permissions')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original TRACE1070 adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 Dome failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
