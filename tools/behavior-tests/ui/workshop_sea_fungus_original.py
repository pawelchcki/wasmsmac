#!/usr/bin/env python3
"""Trace the original Sea Former planting and removing fungus on one shelf tile."""

import argparse
import json
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from ui import workshop_sea_floor_original as height
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'design-workshop-sea-fungus'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}.md'
sea, START, common, tide = height.sea, height.START, height.COMMON, height.tide
SIZE, SITE, HOME = [1024, 768], [21, 67], [19, 67]
TECH = {'name': 'Ecological Engineering', 'source_token': 'EcoEng', 'native_id': 60}
CLEAN, FUNGUS = 0x101002, 0x20
ORDERS = {15: 'PLANT SEA FUNGUS', 14: 'REMOVE SEA FUNGUS'}
OPTIONS = {label: label + ' (6 TURNS)' for label in ORDERS.values()}
EDITOR_STATE = 0x009A64C0


def require(condition, detail):
    if not condition:
        raise ProtocolError(detail)


def fingerprint():
    digest = sha256(height.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, tide.PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare(driver, fixture):
    sources = sea.prepare(driver, fixture)
    files = {path.name.casefold(): path for path in (driver.work / 'game').iterdir()}
    rules = files['alphax.txt'].read_bytes()
    expected = (
        'Fungus,           None,    Sea Fungus,       None,     6,  Remove $STR0,    F, F',
        'Fungus,           EcoEng,  Sea Fungus,       EcoEng,   6,  Plant $STR0,     F, Ctrl+F',
    )
    require(all(line.encode() in rules.splitlines() for line in expected), 'Original stock Sea Fungus rules differ')
    source = files['gaians.txt']
    previous, marker = source.read_bytes(), b'TECH, Indust,'
    require(previous.count(marker) == 1, 'Original isolated Gaian source marker differs')
    current = previous.replace(marker, marker + b' TECH, EcoEng,')
    source.write_bytes(current)
    sources['gaian_source'].update(pre_extra_tech_sha256=sha256(previous).hexdigest(),
                                   overridden_sha256=sha256(current).hexdigest())
    sources['terrain_rules_sha256'] = sha256(rules).hexdigest()
    return sources


def source_setup(spec):
    suite, archive = read_json(sea.CASES), read_json(tide.PREFIX)
    case, = suite['cases']
    source = case['input']
    require(spec['fixture'] == source['fixture'] and spec['additional_starting_technology'] == TECH and
            (spec['work_site'], spec['existing_home'], spec['prepared_checkpoints'], spec['work_turn_limit']) == (SITE, HOME, 19, 7) and
            spec['existing_sea_former_archive_sha256'] == sha256(tide.PREFIX.read_bytes()).hexdigest() and archive['repeat'] == 2,
            'Original Sea Fungus probe requires the exact documented source and bounded route')
    origin = validate_observations(archive, suite)[case['id']]
    count = spec['prepared_checkpoints']
    return source['steps'][:count], origin['trace'][:count]


def inherited_prefix(driver, vision, reader, folder, steps, accepted):
    trace = []
    for step, original in zip(steps, accepted, strict=True):
        identity, control = step['id'], step['input']
        if 'target' in step:
            sea.C.check_input(trace[-1], step)
        if control == 'hold':
            START.timing.hold_units(driver)
            sea.naval.PRODUCTION.opening.wait_turn_complete(driver, vision, folder / 'held-scout.png')
        elif control == 'turn2':
            sea.naval.PRODUCTION.opening.next_turn(driver, vision, folder, identity, 2)
        else:
            height.send(driver, control)
        if identity == sea.FUNDING_END:
            height.send(driver, ('move', 26, 32))
        expected = deepcopy(original)
        expected['world']['players'][0]['owned_tech_ids'].append(TECH['native_id'])

        def read(image):
            state, registry, tiles = height.read_recorder_state(driver, step['screen'])
            readings, elements = sea.render(image, vision, reader, step, state)
            point = {'id': identity, 'input': control, 'screen': step['screen'], 'readouts': readings,
                     'locations': height.layout(image, elements), **state}
            if point != expected:
                raise VisionError(f'Original Sea Former authoring differs beyond declared EcoEng at {identity}')
            return point

        trace.append(height.sample(driver, vision, folder / f'prefix-{identity}.png', read))
    return trace


def named_glyph(image, vision, identity, box, color, expected=None):
    return common.measured_text(image, vision.vision, identity, box, color, None, expected)


def map_hud(image, vision, state, actor, site, cascade=False):
    year = state['world']['turn']
    items = [named_glyph(image, vision, 'mission-year', (784, 725, 902, 742), common.TEAL, f'MISSION YEAR {2100 + year}')]
    items.extend(common.refuel.painted_turn(image, vision.vision))
    face = common.bounds(image, (7, 529, 122, 552), {(57, 50, 18), (51, 19, 7), (136, 69, 28), (161, 86, 15)})
    items.append(common.element('menu-button', 'button', 'MENU', face, 'painted-face-or-label'))
    green = common.GREEN
    ordered = ORDERS.get(actor['order_code'])
    movement_area = (12, 682, 132, 696)
    red = (255, 0, 0)
    shows_spent = red in image.crop(movement_area).getdata()
    for identity, area, ink, label in (
        ('unit-name', (12, 638, 132, 653), green, 'SEA FORMERS'),
        ('unit-stats', (12, 654, 133, 668), green, '(0-2-4)'),
        ('unit-home', (12, 668, 133, 682), green, "GAIA'S LANDING"),
        ('unit-order', (12, 696, 133, 710), green, ordered or 'NO ORDERS'),
        ('unit-movement', movement_area, red if shows_spent else green, 'ALREADY MOVED' if shows_spent else None),
    ):
        items.append(named_glyph(image, vision, identity, area, ink, label))
    if ordered:
        items.append(named_glyph(image, vision, 'turns-to-go', (10, 709, 135, 725), common.YELLOW))
    if not cascade:
        items.extend((named_glyph(image, vision, 'tile-kind', (144, 621, 238, 636), green, 'OCEAN SHELF'),
                      named_glyph(image, vision, 'tile-depth', (144, 635, 238, 651), green, 'DEPTH: 488M'),
                      named_glyph(image, vision, 'tile-coordinates', (185, 678, 236, 696), green, '(21,67)')))
        if site['items'] & FUNGUS:
            items.append(named_glyph(image, vision, 'fungus-label', (144, 650, 239, 668), green, 'SEA FUNGUS'))
    items.append({**sea.recovery.owner_balance(image, vision.vision, state['energy']['1']), 'parent': None})
    return items


def native(driver):
    state, registry, tiles = height.read_recorder_state(driver, 'map')
    with closing(START.NativeMemory(driver)) as memory:
        editor_flags = memory.image_word(EDITOR_STATE)
    editor = {'active': bool(editor_flags & 0x40), 'used': bool(editor_flags & 0x20)}
    require(not any(editor.values()), 'Original Sea Fungus source has active or previously used Scenario Editor')
    actor, = (row for row in state['world']['units'] if row['runtime_id'] == 7)
    site, = (tile for tile in tiles if [tile['x'], tile['y']] == SITE)
    require((actor['owner'], actor['home_base_id'], actor['prototype_id'], actor['x'], actor['y'], actor['damage']) ==
            (1, 0, 68, *SITE, 0) and state['design'] == sea.DESIGN and len(tiles) == len(height.ADJACENCY),
            'Original Sea Former authoring, home, work site or local census has changed')
    require(state['human_base']['project_id'] == 68 and state['queue_size'] == 0 and state['garrison'] == [0] and
            len(state['world']['players']) == 7 and set(state['energy']) == set('1234567'),
            'Original Sea Former city queue, garrison or faction census differs')
    return state, registry, tiles, editor, actor, site


def visible_screen(image, vision, reader, state, actor, site, screen):
    ocr = vision.vision
    if screen == 'breakthrough':
        return height.mining.breakthrough_paint(image, ocr, 'mine-year-2109')[1]
    if screen in ('monument', 'gallery'):
        return sea.C.workshop.monument_layout(image, ocr, 'BACK' if screen == 'monument' else 'CLOSE')
    items = map_hud(image, vision, state, actor, site, screen == 'terraform')
    if screen == 'priorities':
        items.extend(sea.recovery.upgrade.research_locations(image, ocr))
    elif screen == 'terraform':
        items.extend(sea.menu_paint(image, reader, 'terraform-menu'))
    elif screen == 'root-menu' or reader.headers(image):
        items.extend(sea.menu_paint(image, reader, 'former-menu'))
    return items


def click(driver, stage, identity, point=None):
    option, = (element for element in stage['locations']['elements'] if element['id'] == identity)
    left, top, right, bottom = option['bounds']
    where = point or [(left + right) // 2, (top + bottom) // 2]
    require(left <= where[0] < right and top <= where[1] < bottom and option.get('enabled', True),
            f'Original click does not land within its measured enabled {identity} control')
    seq = driver.message_sequence
    driver.click(*where)
    source = Path(driver.log.name).parent / f'control-message-{seq}.json'
    receipt = read_json(source)
    require((receipt['ok'], receipt['point'], receipt['messages'], receipt['target']['origin']) ==
            (True, where, [512, 513, 514], [0, 0]), f'Original {identity} click delivery differs')
    stage['input'] = {'control': identity, 'click_viewport_point': where, 'messages': receipt['messages']}


def interval_changed(before, after, *, moving=None):
    world = deepcopy(before['world'])
    if moving is not None:
        next(row for row in world['units'] if row['runtime_id'] == 7).update(moving)
    return (world == after['world'] and before['energy'] == after['energy'] and
            before['local_tiles'] == after['local_tiles'] and before['editor'] == after['editor'] and
            before['native_registry_sha256'] == after['native_registry_sha256'])


class SeaFungus:
    def __init__(self, driver, vision, reader, folder, spec):
        self.driver, self.vision, self.reader, self.folder = driver, vision, reader, folder
        self.spec = spec
        self.trace = []

    def point(self, phase, year, screen):
        frame = self.folder / f'{phase}.png'

        def read(image):
            state, registry, tiles, editor, actor, site = native(self.driver)
            if state['world']['turn'] != year:
                raise VisionError('Original Sea Fungus year has yet to settle')
            layer = screen
            modal = state['modal_state']
            if layer == 'advance':
                layer = {5: 'priorities', 12: 'breakthrough'}.get(year, 'unmeasured-modal') if modal else 'map'
            require(layer != 'unmeasured-modal', 'Original year paused at an unmeasured modal')
            if modal != int(layer in ('priorities', 'breakthrough', 'monument', 'gallery', 'terraform')):
                raise VisionError('Original Sea Fungus modal does not match the measured screen')
            elements = visible_screen(image, self.vision, self.reader, state, actor, site, layer)
            view, focus, _ = height.camera.camera_and_selection(self.driver, state['world'])
            if focus != [state['map_selection']['mode'], state['map_selection']['unit_runtime_id']]:
                raise VisionError('Original Sea Fungus selection has yet to settle')
            return {'id': phase, 'screen': layer, 'native_turn': year, 'viewport_size': SIZE,
                    'locations': height.layout(image, elements), 'editor': editor, **state,
                    'actor': actor, 'work_site': site, 'local_tiles': tiles,
                    'native_registry_sha256': typed_digest(registry), 'camera_fields': view,
                    'pixel_origin_xy': view[5:7], 'home_viewport_point': height.projection.pixel_for(HOME, view),
                    'site_viewport_point': height.projection.pixel_for(SITE, view)}

        try:
            observed = height.sample(self.driver, self.vision, frame, read, timeout=33)
        except (ProtocolError, VisionError):
            state, registry, terrain, editor, actor, site = native(self.driver)
            readback = {'state': state, 'registry': registry, 'local_tiles': terrain, 'editor': editor, 'actor': actor, 'site': site}
            frame.with_suffix('.stopped.private.json').write_text(json.dumps(readback, indent=2) + '\n')
            raise
        self.trace.append(observed)
        frame.with_suffix('.private.json').write_text(json.dumps(observed, indent=2) + '\n')
        print(f'Observed original {phase} native {year}', file=sys.stderr, flush=True)
        return observed

    def orders(self, source, direction):
        year = source['native_turn']
        menu_open = any(row['id'] == 'root-menu' for row in source['locations']['elements'])
        if not menu_open:
            click(self.driver, source, 'menu-button', [60, 539])
            source = self.point(f'{direction}-root-menu', year, 'root-menu')
        click(self.driver, source, 'menu-5', [27, 445])
        choice = self.point(f'{direction}-terraform-cascade', year, 'terraform')
        require(interval_changed(source, choice), 'Original Sea Fungus menu changes native state')
        label = f'{direction.upper()} SEA FUNGUS'
        control, = (row for row in choice['locations']['elements'] if row['label'] == OPTIONS[label] and row['role'] == 'option')
        click(self.driver, choice, control['id'])
        started = self.point(f'{direction}-start', year, 'map')
        code, = (key for key, text in ORDERS.items() if text == label)
        expected = {**choice['actor'], 'order_code': code, 'work': 2, 'movement_spent': 12}
        require(started['actor'] == expected and interval_changed(choice, started, moving=expected),
                f'Original {label} does not start the measured local order')
        return started

    def next_year(self, current, tag):
        year = current['native_turn'] + 1
        click(self.driver, current, 'turn-button', [890, 584])
        time.sleep(2)
        advancing = self.point(f'{tag}-year-{2100 + year}', year, 'advance')
        if advancing['screen'] == 'breakthrough':
            click(self.driver, advancing, 'breakthrough-ok')
            advancing = self.point(f'{tag}-biogenetics-priorities', year, 'priorities')
            click(self.driver, advancing, 'research-ok')
            advancing = self.point(f'{tag}-monument', year, 'monument')
            click(self.driver, advancing, 'monument-control')
            advancing = self.point(f'{tag}-monument-gallery', year, 'gallery')
            click(self.driver, advancing, 'monument-control')
        elif advancing['screen'] == 'priorities':
            click(self.driver, advancing, 'research-ok')
        else:
            return advancing
        return self.point(f'{tag}-year-{2100 + year}-resumed', year, 'map')

    def finish_order(self, stage, direction, expected_items):
        for _ in range(self.spec['work_turn_limit']):
            if stage['actor']['order_code'] == 0:
                break
            stage = self.next_year(stage, direction)
        require((stage['actor']['order_code'], stage['actor']['work'], stage['work_site']['items']) == (0, 0, expected_items),
                f'Original Sea Former did not complete {direction} within its declared bound')
        return stage

    def run(self):
        ready = self.point('clean-shelf-before-planting', 2, 'map')
        require(ready['work_site']['items'] == CLEAN and ready['map_selection']['unit_runtime_id'] == 7,
                'Original prepared Sea Former is not selected on its bare shelf')
        plant = self.orders(ready, 'plant')
        planted = self.finish_order(plant, 'plant', CLEAN | FUNGUS)
        refreshed = self.next_year(planted, 'restore-sea-movement')
        require(refreshed['map_selection']['unit_runtime_id'] == 7 and refreshed['actor']['movement_spent'] == 0 and
                refreshed['work_site']['items'] == CLEAN | FUNGUS, 'Original planted Sea Former did not regain movement')
        remove = self.orders(refreshed, 'remove')
        cleared = self.finish_order(remove, 'remove', CLEAN)
        return {'planting_order': plant['actor']['order_code'], 'planting_settled_native_turn': planted['native_turn'],
                'removal_order': remove['actor']['order_code'], 'removal_settled_native_turn': cleared['native_turn'],
                'same_site': SITE, 'tile_item_words': [ready['work_site']['items'], planted['work_site']['items'], cleared['work_site']['items']]}


def capture(args, spec, folder):
    steps, accepted = source_setup(spec)
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = sea.menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = height.mining.MiningDriver(args.assets, args.wine, folder)
        stack.callback(driver.close)
        sources = prepare(driver, spec['fixture'])
        START.setup(driver, observer, vision, folder, spec['fixture']['seed'])
        prefix = inherited_prefix(driver, vision, reader, folder, steps, accepted)
        (folder / 'inherited-prefix.private.json').write_text(json.dumps(prefix, indent=2) + '\n')
        adapter = SeaFungus(driver, vision, reader, folder, spec)
        outcome = adapter.run()
        metadata = dict(driver.metadata, **sources,
                        inherited_source_sha256=spec['existing_sea_former_archive_sha256'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        result = {'space': 'viewport-pixels-top-left', 'size': SIZE, 'verified_prefix': [step['id'] for step in prefix],
                  'prepared_native_tech_ids': prefix[0]['world']['players'][0]['owned_tech_ids'],
                  'verified_prefix_sha256': typed_digest(prefix), 'trace': adapter.trace, 'outcome': outcome}
        (folder / 'completed-sea-fungus-case.json').write_text(json.dumps({'reference': metadata, 'output': result}, indent=2) + '\n')
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{key}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected original Sea Fungus case')
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original Sea Fungus requires owner-only artifacts')
    folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, case['input'], folder)
    require(fingerprint() == before, 'Original Sea Fungus source changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
