#!/usr/bin/env python3
"""Measure funded land height work and leveling in the pinned original game."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import original as start, ai_opening_original as opening
from state_trace.base_operations_locations_original import text_geometry
from state_trace.world_locations_original import MAP_RECORD_BYTES, tiles_at_checkpoint
from ui import former_work_sources as sources, ingame_menu_locations_original as menus
from ui import workshop_sea_colony_original as shared
from ui import workshop_sea_floor_original as height
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
HOME, SITE = (19, 67), (21, 67)
WORKER = 1
MAP_DATA_START = 15 + 0xAA4
MAP_WIDTH, MAP_HEIGHT = 40, 80
MAP_TILE_POINTER = 0x0094A30C
EXECUTABLE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
RULES = 'bb01e3ac23793da0a46713f4851d65e63b599c24aef8300ffe45e7e57b332c42'
send = shared.original.CONTROLS.send_control


def require(condition, message):
    if not condition:
        raise ProtocolError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint(case_file):
    hash_sources = sha256((shared.fingerprint() + height.fingerprint() + opening.fingerprint()).encode('ascii'))
    for path in (Path(__file__), case_file, Path(sources.__file__), Path(menus.__file__),
                 Path(sys.modules[text_geometry.__module__].__file__), Path(sys.modules[tiles_at_checkpoint.__module__].__file__)):
        hash_sources.update(path.read_bytes())
    return hash_sources.hexdigest()


def tile_offset(xy):
    x, y = xy
    return (y * (MAP_WIDTH // 2) + x // 2) * MAP_RECORD_BYTES


def prepare(driver, fixture):
    require(fixture == {'seed': 1, 'land_contour': 84, 'rocky_site': list(SITE),
                        'starting_energy_bonus': 250, 'starting_technology': 'EnvEcon', 'starting_unit': 1},
            'Original land height fixture inputs differ')
    game = driver.work / 'game'
    rules, = [file for file in game.iterdir() if file.name.casefold() == 'alphax.txt']
    rules_sha = digest(rules)
    require(rules_sha == RULES, 'Original land height requires unmodified pinned expansion rules')
    maps = game / 'maps'
    for file in maps.iterdir():
        if file.is_file() and file.suffix.casefold() == '.mp':
            file.unlink()
    terrain = bytearray(sources.arid_map())
    for tile in range(MAP_WIDTH * MAP_HEIGHT // 2):
        index = MAP_DATA_START + tile * MAP_RECORD_BYTES
        terrain[index:index + 2] = bytes([128, fixture['land_contour']])
    terrain[MAP_DATA_START + tile_offset(SITE) + 5] = 128
    (maps / 'PLANET.MP').write_bytes(terrain)
    faction, = [file for file in game.iterdir() if file.name.casefold() == 'gaians.txt']
    prior = faction.read_bytes()
    bonus = sources.free_former(prior)
    marker = b'TECH, Ecology, SOCIAL,'
    require(bonus.count(marker) == 1, 'Original Gaian technology and energy source marker differs')
    modified = bonus.replace(marker, b'TECH, Ecology, TECH, EnvEcon, ENERGY, 250, SOCIAL,')
    faction.write_bytes(modified)
    return {'map_sha256': sha256(terrain).hexdigest(), 'original_rules_sha256': rules_sha,
            'gaian_source': {'original_sha256': sha256(prior).hexdigest(), 'overridden_sha256': sha256(modified).hexdigest()}}


def native(driver, full_map):
    state = shared.native(driver)
    world = state['world']
    require([p['id'] for p in world['players'] if p['alive']] == list(range(1, 8))
            and [p['id'] for p in world['players'] if p['is_human']] == [1],
            'Original land height fixture lost its seven-faction Gaian roster')
    require(state['editor'] == {'active': False, 'used': False}, 'Original Former work entered the Scenario Editor')
    actor, = [row for row in world['units'] if row['runtime_id'] == WORKER]
    require((actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['damage']) == (1, 1, -1, 0),
            'Original selected Former changed native identity, home or damage')
    with_memory = start.NativeMemory(driver)
    try:
        base = with_memory.image_word(MAP_TILE_POINTER)
        require(base != 0, 'Original land height tile storage is absent')
        raw = with_memory.read(base + tile_offset(SITE), MAP_RECORD_BYTES)
        require(with_memory.image_word(MAP_TILE_POINTER) == base, 'Original native tile storage moved during work observation')
    finally:
        with_memory.close()
    state['work_tile'] = {**state['route_tiles'][1], 'climate': raw[0], 'rockiness_code': raw[5] >> 6,
                          'native_items': int.from_bytes(raw[8:12], 'little')}
    state['work_site_viewport_point'] = state.pop('refusal_viewport_point')
    del state['founding_viewport_point'], state['route_tiles']
    if full_map:
        state['terrain'] = tiles_at_checkpoint(driver, world['map'])
    return state, actor


def control(driver, point, box):
    x, y = point
    l, t, r, b = box
    require(l <= x < r and t <= y < b, 'Original click misses the independently painted target')
    send(driver, point)


def center(rectangle):
    left, top, right, bottom = rectangle
    return [(left + right) // 2, (top + bottom) // 2]


def hud(vision, image):
    ocr = vision.vision
    green = height.COMMON.GREEN
    fields = [('tile-height', (144, 621, 239, 637), green), ('tile-surface', (144, 637, 239, 651), green),
              ('hud-unit-name', (12, 638, 136, 654), green), ('hud-unit-line-3', (12, 668, 136, 683), green),
              ('hud-unit-status', (12, 696, 136, 710), green)]
    rows = [shared.element(identity, 'text', measured['text'], measured['bounds'], 'glyph-pixels')
            for identity, area, ink in fields if any(pixel == ink for pixel in image.crop(area).getdata())
            for measured in (text_geometry(image, ocr, area, ink),)]
    rectangle = (180, 677, 244, 696)
    if any(pixel == green for pixel in image.crop(rectangle).getdata()):
        value = height.COMMON.text(image, rectangle, green, ocr, compact=True)
        rows.append(shared.element('tile-position', 'text', value, shared.bounds(image, rectangle, {green}), 'glyph-pixels'))
    return rows


def snapshot(driver, vision, directory, name, turn, modal, *, painter=None, full_map=False, receipt=None):
    frame = directory / f'{name}.png'
    prior, failure = None, None
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        state, worker = native(driver, full_map)
        if state['world']['turn'] > turn:
            raise ProtocolError(f'Original advanced past the recorded checkpoint {name}')
        try:
            if (state['world']['turn'], state['modal_state']) != (turn, modal):
                raise VisionError('Original year or modal has not settled')
            with vision.Image.open(frame) as source:
                image = source.convert('RGB')
            require(image.size == shared.VIEWPORT, 'Original land terrain requires the measured unscaled viewport')
            extras = painter(image) if painter else []
            details = {'id': name, 'input': receipt, 'worker': worker, **state,
                       'locations': {'space': shared.spatial.VIEWPORT_SPACE, 'size': list(image.size),
                                     'elements': hud(vision, image) + extras}}
            if details == prior:
                (directory / f'{name}.private.json').write_text(json.dumps(details, indent=2) + '\n')
                return details
            prior = details
        except (VisionError, ValueError) as issue:
            prior, failure = None, issue
        time.sleep(.2)
    raise ProtocolError(f'Original land height stage {name} did not settle: {failure}')


def visible_control(identity, label, rectangle, **attrs):
    return shared.element(identity, 'option', label, rectangle, 'painted-control', **attrs)


def menu_paint(image, reader, label):
    panel = menus.observe(image, reader)
    if len(panel['headers']) != 9 or bool(panel['child']) != bool(label):
        raise VisionError('Original Terraform menu has not opened to the expected level')
    header = panel['headers'][5]
    if (header['label'], header['active']) != ('TERRAFORM', bool(label)):
        raise VisionError('Original Terraform header does not have the requested focus')
    rows = [visible_control('terraform-header', header['label'], header['bounds'], selected=header['active'])]
    if label:
        if panel['child']['parent_index'] != 5:
            raise VisionError('Original Former child menu belongs to another header')
        matching = [r for r in panel['child']['rows'] if r.get('label', '').startswith(label + ' (')]
        if len(matching) != 1 or matching[0]['tone'] != 'light':
            raise VisionError('Original land height command is not uniquely available')
        target = matching[0]
        rows.extend((visible_control('work-command', target['label'], target['bounds'], enabled=True),
                     shared.element('command-label', 'text', target['label'], target['glyph_bounds'], 'glyph-pixels')))
    return rows


def quote_paint(image, vision, verb, reserve, focused):
    ocr = vision.vision
    ink = height.SPECIAL.BLUE
    title = text_geometry(image, ocr, (418, 260, 608, 280), ink)
    body = text_geometry(image, ocr, (270, 288, 748, 309), ink)
    numbers = re.search(r'WILL COST (\d+) CREDITS .*RESERVES ARE (\d+)', body['text'])
    if title['text'] != 'PLANETARY ECOLOGIST' or not numbers or int(numbers[2]) != reserve:
        raise VisionError(f'Original Planetary Ecologist quote differs: {body["text"]!r}')
    cost = int(numbers[1])
    if not 0 < cost <= reserve:
        raise VisionError('Original height-work quote is not affordable')
    word = text_geometry(image, ocr, (400, 290, 488, 308), (132, 192, 200))
    if word['text'] != verb:
        raise VisionError(f'Original terrain payment requests a different operation: {word["text"]!r}')
    rows = [shared.element('quote-title', 'text', title['text'], title['bounds'], 'glyph-pixels'),
            shared.element('quote-cost-reserve', 'text', body['text'], body['bounds'], 'glyph-pixels', cost=cost, reserve=reserve),
            shared.element('quote-verb', 'text', word['text'], word['bounds'], 'glyph-pixels')]
    for index, (identity, expected) in enumerate((('cancel', 'CANCEL ACTION.'), ('expend', f'EXPEND {cost} CREDITS.'))):
        top = 340 + 22 * index
        selected = image.getpixel((700, top + 10)) in height.COMMON.refuel.ACTIVATED
        label = text_geometry(image, ocr, (274, top + 2, 423, top + 20), height.SPECIAL.BLACK)
        if label['text'] != expected or selected != (identity == focused):
            raise VisionError(f'Original payment control differs: {label["text"]!r}, focus {selected}')
        rectangle = shared.bounds(image, (271, top, 750, top + 21), shared.spatial.CONTROL_FILL)
        rows.extend((visible_control(identity, expected, rectangle, selected=selected),
                     shared.element(identity + '-caption', 'text', expected, label['bounds'], 'glyph-pixels')))
    rows.extend(height.sea.painted_button(image, ocr, 'quote-ok', (270, 390, 750, 415), None))
    return rows


def element(stage, identity):
    found, = [item for item in stage['locations']['elements'] if item['id'] == identity]
    return found


def pay_or_start(driver, vision, directory, before, specification):
    turn, reserve = before['world']['turn'], before['energy']['1']
    command = element(before, 'work-command')
    position = center(command['bounds'])
    control(driver, position, command['bounds'])
    receipt = {'click_viewport_point': position, 'source_element': 'work-command'}
    quote_verb = specification['quote_verb']
    if quote_verb is None:
        return [snapshot(driver, vision, directory, 'assigned', turn, 0, receipt=receipt)], 0
    quote = snapshot(driver, vision, directory, 'payment-offered', turn, 1, receipt=receipt,
                     painter=lambda image: quote_paint(image, vision, quote_verb, reserve, 'cancel'))
    row = element(quote, 'expend')
    position = center(row['bounds'])
    control(driver, position, row['bounds'])
    focus = snapshot(driver, vision, directory, 'expend-selected', turn, 1,
                     receipt={'click_viewport_point': position, 'source_element': 'expend'},
                     painter=lambda image: quote_paint(image, vision, quote_verb, reserve, 'expend'))
    cost = element(focus, 'quote-cost-reserve')['cost']
    require(all(point['energy'] == before['energy'] and point['worker'] == before['worker']
                and point['world'] == before['world'] and point['work_tile'] == before['work_tile'] for point in (quote, focus)),
            'Original quote or focus changed the native world before confirmation')
    ok = element(focus, 'quote-ok')
    position = center(ok['bounds'])
    control(driver, position, ok['bounds'])
    return [quote, focus, snapshot(driver, vision, directory, 'assigned', turn, 0,
                                   receipt={'click_viewport_point': position, 'source_element': 'quote-ok'})], cost


def research_interruption(driver, vision, directory, turn, trace, receipt):
    stage = snapshot(driver, vision, directory, 'biogenetics', turn, 1, receipt=receipt,
                     painter=lambda image: height.mining.breakthrough_paint(image, vision.vision, 'mine-year-2109')[1])
    trace.append(stage)
    ok = element(stage, 'breakthrough-ok')
    click = center(ok['bounds'])
    control(driver, click, ok['bounds'])
    stage = snapshot(driver, vision, directory, 'research-priorities', turn, 1,
                     receipt={'click_viewport_point': click, 'source_element': 'breakthrough-ok'},
                     painter=lambda image: height.sea.recovery.upgrade.research_locations(image, vision.vision))
    trace.append(stage)
    ok = element(stage, 'research-ok')
    click = center(ok['bounds'])
    control(driver, click, ok['bounds'])
    receipt = {'click_viewport_point': click, 'source_element': 'research-ok'}
    for name, label in (('discovery-monument', 'BACK'), ('monument-gallery', 'CLOSE')):
        stage = snapshot(driver, vision, directory, name, turn, 1, receipt=receipt,
                         painter=lambda image: height.sea.C.workshop.monument_layout(image, vision.vision, label))
        trace.append(stage)
        button = element(stage, 'monument-control')
        click = center(button['bounds'])
        control(driver, click, button['bounds'])
        receipt = {'click_viewport_point': click, 'source_element': 'monument-control'}
    return receipt


def finish(driver, vision, directory, assigned, trace, effect):
    current = assigned
    for turn in range(3, 17):
        for index in range(4):
            active = current['map_selection']['unit_runtime_id']
            if active in {-1, WORKER}:
                break
            worker, = [unit for unit in current['world']['units'] if unit['runtime_id'] == active]
            require(worker['owner'] == 1, 'Original selected a different faction before end-turn')
            send(driver, 'h')
            current = snapshot(driver, vision, directory, f'hold-{turn - 1}-{index}', turn - 1, 0, receipt={'key': 'h'})
            trace.append(current)
        opening.next_turn(driver, vision, directory, f'advance-{turn}', turn)
        receipt = {'click_viewport_point': [890, 584], 'source_element': 'turn-complete'}
        if native(driver, False)[0]['modal_state'] == 1:
            receipt = research_interruption(driver, vision, directory, turn, trace, receipt)
        current = snapshot(driver, vision, directory, f'work-{turn}', turn, 0, receipt=receipt)
        require((current['worker']['x'], current['worker']['y']) == SITE, 'Original work actor moved off the declared site')
        trace.append(current)
        if current['worker']['order_code'] == 0:
            finished = snapshot(driver, vision, directory, 'completed', turn, 0, full_map=True)
            trace.append(finished)
            old, new = assigned['work_tile'], finished['work_tile']
            field, direction = {'raise': ('contour', 1), 'lower': ('contour', -1), 'level': ('rockiness_code', -1)}[effect]
            require((new[field] - old[field]) * direction > 0 and finished['worker']['work'] == 0,
                    'Original work completed without the guarded terrain transition')
            return {'native_turn': turn, 'tile_before': old, 'tile_after': new, 'worker': finished['worker']}
        require(current['worker']['order_code'] == assigned['worker']['order_code'] and current['work_tile'] == assigned['work_tile'],
                'Original in-progress work changed the job or altered the site early')
    raise ProtocolError('Original land height job did not finish in the declared turn window')


def capture(args, directory, case):
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (1 << 30),
            'New original test runtime requires 4 GiB scratch available')
    with ExitStack() as stack:
        setup = start.base.FactionVision()
        stack.callback(setup.vision.close)
        vision = start.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = menus.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = start.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        require(driver.metadata['executable_sha256'] == EXECUTABLE, 'Original land height executable differs')
        source = prepare(driver, case['fixture'])
        start.setup(driver, setup, vision, directory, case['fixture']['seed'])
        initial = snapshot(driver, vision, directory, 'opening-map', 1, 0)
        require(initial['map_selection'] == {'mode': 1, 'unit_runtime_id': 0}
                and (initial['worker']['x'], initial['worker']['y']) == HOME,
                'Original Scout or independent Former opening differs')
        send(driver, 'h')
        held = snapshot(driver, vision, directory, 'scout-held', 1, 0, receipt={'key': 'h'})
        require(held['map_selection'] == {'mode': 1, 'unit_runtime_id': WORKER}, 'Original Former was not selected after Hold')
        send(driver, 'KP_Right')
        moved = snapshot(driver, vision, directory, 'work-site-reached', 1, 0, receipt={'key': 'KP_Right'})
        require((moved['worker']['x'], moved['worker']['y']) == SITE, 'Original east movement reached a different site')
        opening.next_turn(driver, vision, directory, 'prepare-turn', 2)
        ready = snapshot(driver, vision, directory, 'ready', 2, 0, full_map=True)
        require((ready['worker']['order_code'], ready['worker']['work'], ready['worker']['movement_spent'],
                 ready['work_tile']['contour'], ready['work_tile']['rockiness_code']) == (0, 0, 0, 84, 2)
                and ready['map_selection'] == {'mode': 1, 'unit_runtime_id': WORKER},
                'Original work site or ready stock Former differs before the command')
        send(driver, [24, 538])
        root = snapshot(driver, vision, directory, 'root-menu', 2, 0, painter=lambda image: menu_paint(image, reader, None),
                        receipt={'click_viewport_point': [24, 538]})
        box = element(root, 'terraform-header')['bounds']
        position = center(box)
        control(driver, position, box)
        before = snapshot(driver, vision, directory, 'terraform-menu', 2, 1,
                          painter=lambda image: menu_paint(image, reader, case['menu_label']),
                          receipt={'click_viewport_point': position, 'source_element': 'terraform-header'})
        frames, cost = pay_or_start(driver, vision, directory, before, case)
        trace = [initial, held, moved, ready, root, before, *frames]
        assigned = frames[-1]
        require(assigned['energy'] == {**before['energy'], '1': before['energy']['1'] - cost}
                and assigned['work_tile'] == before['work_tile'] and assigned['worker']['order_code'] != 0,
                'Original job did not debit the measured amount and start work on the unchanged tile')
        result = finish(driver, vision, directory, assigned, trace, case['effect'])
        metadata = {**driver.metadata, **source, 'ocr_version': vision.vision.version,
                    'ocr_model_sha256': vision.vision.model_sha256}
    return metadata, {'viewport_size': list(shared.VIEWPORT), 'work_site_xy': list(SITE),
                      'cost': cost, 'trace': trace, 'completion': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('--action', choices=('raise', 'lower', 'level'), required=True)
    args = parser.parse_args()
    case_file = HERE / 'cases' / f'land-former-height-{args.action}.json'
    request = load_request()
    require(request == probe_request(read_json(case_file)), 'Original land height case differs from the declared input')
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original land height artifacts require owner-only permissions')
    case, = request['cases']
    adapter = fingerprint(case_file)
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    print(f'Private original land Former work artifacts: {directory}', file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case['input'])
    require(fingerprint(case_file) == adapter, 'Original land height recorder changed during capture')
    write_response({**metadata, 'contract': case['algorithm'], 'adapter_sha256': adapter},
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
