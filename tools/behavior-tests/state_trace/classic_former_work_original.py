#!/usr/bin/env python3
"""Record stock Former work and compounds in the actual classic Alpha Centauri."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import classic_former_original as fixture
from ui import ingame_menu_locations_original as menus
from ui import workshop_queued_upgrade_original as research
from ui import workshop_research_auto_design_original as monuments
from ui.save_load_locations_original import bounds, element, text
from ui.spatial import CONTROL_FILL, VIEWPORT_SPACE
from ui.vision import VisionError

CASES = Path(__file__).with_name('cases') / 'classic-former-work.json'
HOVERED_MENU = {(136, 69, 28), (161, 86, 15), (255, 255, 255)}
ROOT_MENU_BORDER = (14, 34, 67)
TERRAIN_FIELDS = {'contour', 'climate', 'rockiness', 'items', 'landmarks'}
WORK_BITS = {
    'CULTIVATE FARM': 0x8000, 'CONSTRUCT MINE': 0x10, 'CONSTRUCT SOLAR COLLECTOR': 0x40,
    'PLANT FOREST': 0x200000, 'BUILD ROAD': 0x4, 'REMOVE FUNGUS': 0x20, 'PLANT FUNGUS': 0x20,
    'CONSTRUCT SENSOR ARRAY': 0x80000000, 'BUILD MAG TUBE': 0x8, 'FARM+SOLAR+ROAD': 0x8044,
    'FARM+MINE+ROAD': 0x8014, 'CONSTRUCT SOIL ENRICHER': 0x80000,
    'CONSTRUCT CONDENSER': 0x400000, 'CONSTRUCT ECHELON MIRROR': 0x800000,
}


def fingerprint():
    digest = sha256(fixture.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, Path(menus.__file__), Path(research.__file__), Path(monuments.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def layout(image, rows):
    return {'size': list(image.size), 'space': VIEWPORT_SPACE, 'elements': rows}


def center(box):
    left, top, right, bottom = box
    return [(left + right) // 2, (top + bottom) // 2]


def item(point, identity):
    matches = [row for row in point['locations']['elements'] if row['id'] == identity]
    if len(matches) != 1:
        raise ProtocolError(f'Original Classic checkpoint has no unique {identity} control')
    return matches[0]


def click(driver, row):
    xy = center(row['bounds'])
    driver.click(*xy)
    return {'control': row['id'], 'input_viewport_point': xy, 'input_target_bounds': row['bounds']}


def map_layout(image, ocr, year):
    hud = fixture.hud
    menu_colors = HOVERED_MENU if image.getpixel((20, 536)) in HOVERED_MENU else hud.HUD_BUTTON
    rows = [fixture.turn_button(image, ocr),
            element('menu', 'button', 'MENU', hud.button_face(image, (8, 528, 120, 548), (20, 536), menu_colors),
                    'painted-control'),
            element('unit-pane', 'panel', 'Selected unit', hud.frame(image, (4, 568, 138, 763), hud.GREEN_OUTLINE),
                    'painted-frame'),
            element('tile-pane', 'panel', 'Selected tile', hud.frame(image, (138, 568, 242, 701), hud.GREEN_OUTLINE),
                    'painted-frame')]
    for identity, caption, area, ink in (
        ('mission-year', f'MISSION YEAR {year}', (784, 726, 900, 741), hud.TEAL_TEXT),
        ('energy', None, (784, 742, 900, 759), hud.TEAL_TEXT),
        ('unit-name', None, (9, 638, 133, 652), hud.GREEN_TEXT),
        ('work-status', None, (9, 696, 133, 710), hud.GREEN_TEXT),
        ('work-countdown', None, (9, 710, 133, 725), (255, 255, 0)),
    ):
        if ink not in image.crop(area).getdata() and not caption:
            continue
        readback = {}
        try:
            label = text(image, area, ink, ocr)
        except VisionError:
            if caption:
                raise
            label = None
            readback['readback'] = 'ambiguous-ocr'
        if caption and label.replace(' ', '') != caption.replace(' ', ''):
            raise VisionError('Original Classic painted year differs from the native turn')
        rows.append(element(identity, 'text', label, bounds(image, area, {ink}), 'glyph-pixels', **readback))
    ys = [y for y in range(619, 701) if any(image.getpixel((x, y)) == hud.GREEN_TEXT for x in range(145, 239))]
    for index, (_, run) in enumerate(groupby(enumerate(ys), key=lambda pair: pair[1] - pair[0])):
        band = [y for _, y in run]
        area = (145, band[0], 239, band[-1] + 1)
        box = bounds(image, area, {hud.GREEN_TEXT})
        try:
            label = text(image, area, hud.GREEN_TEXT, ocr, compact=box[0] >= 180)
        except VisionError:
            rows.append(element(f'tile-text-{index}', 'text', None, box, 'glyph-pixels', 'tile-pane',
                                readback='ambiguous-ocr'))
        else:
            rows.append(element(f'tile-text-{index}', 'text', label, box, 'glyph-pixels', 'tile-pane'))
    return layout(image, rows)


def menu_layout(image, reader, child):
    original = menus.observe(image, reader)
    if len(original['headers']) != 9 or bool(original['child']) != child:
        raise VisionError('Original Classic menu is not on the requested layer')
    rows = [element('main-menu', 'menu', 'Main menu', original['menu_bounds'], 'painted-menu')]
    for header in original['headers']:
        identity = f'header-{header["index"]}'
        rows.extend((element(identity, 'option', header['label'], header['bounds'], 'painted-control',
                             'main-menu', selected=header['active']),
                     element(identity + '-caption', 'text', header['label'], header['glyph_bounds'],
                             'glyph-pixels', identity)))
    if child:
        subtree = original['child']
        if subtree['parent_index'] != 5:
            raise VisionError('The original Classic menu opened a different category')
        rows.append(element('terraform', 'menu', 'Terraform', subtree['bounds'], 'painted-menu', 'header-5'))
        for row in subtree['rows']:
            identity = f'terraform-row-{row["index"]}'
            label = row.get('label')
            if label == 'FARM+SOLARTROAD':
                label = 'FARM+SOLAR+ROAD'
            role = 'option' if label else 'separator'
            extra = {'enabled': row['tone'] == 'light'} if label else {}
            rows.append(element(identity, role, label, row['bounds'], 'painted-control', 'terraform', **extra))
            if not label:
                continue
            glyph, shortcut = row['glyph_bounds'], row['right_glyph_bounds']
            if shortcut:
                ink, = (rgb for rgb, tone in reader.FONTS.items() if tone == row['tone'])
                glyph = bounds(image, (glyph[0], glyph[1], shortcut[0], glyph[3]), {ink})
                try:
                    glyph_label = text(image, tuple(shortcut), ink, reader.vision, compact=True)
                except VisionError:
                    glyph_label = None
                rows.append(element(identity + '-shortcut', 'text', glyph_label, shortcut, 'glyph-pixels', identity))
            rows.append(element(identity + '-caption', 'text', label, glyph, 'glyph-pixels', identity))
    return layout(image, rows)


def modal_layout(image, ocr, year, story=False):
    if story:
        box = bounds(image, (12, 180, 645, 586), {(60, 148, 124)})
        if box[2] - box[0] < 400 or box[3] - box[1] < 100:
            raise VisionError('Original Classic Book of Planet story has not revealed its text area')
        return layout(image, [element('interlude-story', 'document', 'Book of Planet story', box, 'glyph-pixels')])
    title_box, ink = (449, 285, 576, 315), (92, 124, 188)
    if ink in image.crop(title_box).getdata():
        try:
            is_interlude = text(image, title_box, ink, ocr) == 'INTERLUDE'
        except VisionError:
            is_interlude = False
        if is_interlude:
            book_box = (418, 364, 602, 391)
            if text(image, book_box, ink, ocr) != 'THE BOOK OF PLANET':
                raise VisionError('Original Classic Interlude attribution has not painted')
            date_box = (451, 401, 575, 429)
            if not text(image, date_box, ink, ocr).endswith(str(year)):
                raise VisionError('Original Classic Interlude date differs from the native mission year')
            return layout(image, [
                element('interlude-title', 'text', 'INTERLUDE', bounds(image, title_box, {ink}), 'glyph-pixels'),
                element('interlude-book', 'text', 'THE BOOK OF PLANET', bounds(image, book_box, {ink}), 'glyph-pixels'),
                element('interlude-year', 'text', str(year), bounds(image, date_box, {ink}), 'glyph-pixels'),
                element('interlude-ok', 'button', 'OK', bounds(image, (197, 476, 824, 513), CONTROL_FILL),
                        'painted-control'),
            ])
    painters = (
        lambda: research.research_locations(image, ocr),
        lambda: monuments.monument_layout(image, ocr, 'BACK'),
        lambda: monuments.monument_layout(image, ocr, 'CLOSE'),
    )
    for painter in painters:
        try:
            return layout(image, painter())
        except VisionError:
            pass
    title_box = (314, 99, 711, 124)
    title = text(image, title_box, (104, 140, 196), ocr)
    if not title.startswith('OUR RESEARCHERS HAVE MADE A BREAKTHROUGH'):
        raise VisionError(f'Unrecognized original Classic ordinary-turn dialog {title!r}')
    area = (374, 130, 651, 177)
    inks = ((173, 196, 192), (88, 140, 44), (232, 212, 140), (116, 192, 160), (120, 164, 212))
    ink = max(inks, key=lambda color: sum(pixel == color for pixel in image.crop(area).getdata()))
    technology = text(image, area, ink, ocr)
    button_box = bounds(image, (250, 647, 775, 674), {(103, 91, 181), (28, 80, 99)})
    return layout(image, [element('breakthrough-title', 'text', title, bounds(image, title_box, {(104, 140, 196)}),
                                  'glyph-pixels'),
                          element('technology-title', 'text', technology, bounds(image, area, {ink}), 'glyph-pixels'),
                          element('breakthrough-ok', 'button', 'OK', button_box, 'painted-control')])


class Trace:
    def __init__(self, driver, vision, reader, folder, former_slot, site):
        self.driver, self.vision, self.reader, self.folder = driver, vision, reader, folder
        self.slot, self.site = former_slot, site
        self.rows = []
        self.previous_tiles = None

    def checkpoint(self, phase, turn, action=None, layer='map', prior_work=None):
        path = self.folder / f'{phase}.png'
        deadline = time.monotonic() + 40
        previous, failure = None, None
        while time.monotonic() < deadline:
            try:
                self.driver.snapshot(path)
                state = fixture.native(self.driver)
                if state['world']['turn'] != turn:
                    raise VisionError(f'Original Classic native year is {state["world"]["turn"]}, expected {turn}')
                with self.vision.Image.open(path) as frame:
                    image = frame.convert('RGB')
                    if image.size != fixture.VIEWPORT:
                        raise ProtocolError('Original Classic Former must use the physical 1024×768 display')
                    point = self.paint(image, state, phase, layer, action, prior_work)
                if point == previous:
                    self.previous_tiles = state['tiles']
                    self.rows.append(point)
                    (self.folder / f'{phase}.native.private.json').write_text(
                        json.dumps({'point': point, 'tiles': state['tiles']}, indent=2) + '\n')
                    print(f'Observed original Classic {phase}', file=sys.stderr, flush=True)
                    return point
                previous = point
            except VisionError as error:
                previous, failure = None, error
            time.sleep(.15)
        raise VisionError(f'Original Classic Former {phase} did not settle: {failure}')

    def paint(self, image, state, phase, layer, action, prior_work):
        worker = state['world']['units'][self.slot]
        story = (action or {}).get('control') == 'interlude-ok'
        if layer in ('root', 'terraform'):
            locations = menu_layout(image, self.reader, layer == 'terraform')
        elif state['modal'] or story:
            if layer != 'ordinary-turn':
                raise VisionError('Original Classic map remained modal')
            locations = modal_layout(image, self.vision.vision, 2100 + state['world']['turn'], story=story)
        else:
            if prior_work and (worker['order'], worker['work'], worker['spent']) == (*prior_work, 0):
                raise VisionError('Original Classic exposed a map frame before current-year work was processed')
            locations = map_layout(image, self.vision.vision, 2100 + state['world']['turn'])
            if all(image.getpixel((4, y)) == ROOT_MENU_BORDER for y in range(349, 511)):
                locations['elements'].extend(menu_layout(image, self.reader, False)['elements'])
        if (worker['owner'], worker['prototype_id'], worker['damage'], [worker['x'], worker['y']]) != (1, 1, 0, self.site):
            raise ProtocolError('Original Classic stock Former left the declared action site or changed identity')
        census = state['tiles']
        point = {'phase': phase, **{key: value for key, value in state.items() if key != 'tiles'},
                 'worker': worker, 'work_tile': fixture.at_tile(state, self.site),
                 'tile_census_sha256': hash_value(census), 'locations': locations}
        if self.previous_tiles:
            changes = []
            for previous, current in zip(self.previous_tiles['tiles'], census['tiles'], strict=True):
                if previous[:2] != current[:2]:
                    raise ProtocolError('Original Classic complete tile census changed coordinates')
                delta = {key: [old, new] for key, old, new in zip(census['tile_columns'], previous, current, strict=True)
                         if key in TERRAIN_FIELDS and old != new}
                if delta:
                    changes.append({'tile_xy': current[:2], 'columns': delta})
            point['changed_terrain'] = changes
        if action:
            point['action'] = action
        return point

    def advance(self, turn):
        previous = self.rows[-1]
        if previous['selection'][0] == 1 and previous['selection'][1] not in (-1, self.slot):
            actor = previous['world']['units'][previous['selection'][1]]
            if actor['owner'] != 1 or actor['order'] != 0:
                raise ProtocolError('Unexpected active actor during original Classic Former work')
            fixture.raw_key(self.driver, 'h')
            previous = self.checkpoint(f'held-{turn - 1}-{actor["slot"]}', turn - 1,
                                       {'key': 'h', 'actor_slot': actor['slot']})
        action = click(self.driver, item(previous, 'turn-complete'))
        worker = previous['worker']
        prior_work = (worker['order'], worker['work']) if worker['order'] else None
        for index in range(8):
            point = self.checkpoint(f'year-{2100+turn}-{index}', turn, action, 'ordinary-turn', prior_work)
            elements = point['locations']['elements']
            if any(row['id'] == 'turn-complete' for row in elements):
                return point
            control, = [entry for entry in elements if entry['id'] in (
                'breakthrough-ok', 'research-ok', 'monument-control', 'interlude-ok', 'interlude-story')]
            action = click(self.driver, control)
        raise ProtocolError('Original Classic did not reach a settled map after the observed notices')

    def issue(self, command, index, current):
        turn = current['world']['turn']
        if current['selection'] != [1, self.slot] or current['worker']['spent']:
            raise ProtocolError('Original Classic Former is not selected with movement at command time')
        root = current
        if not any(row['id'] == 'main-menu' for row in current['locations']['elements']):
            root = self.checkpoint(f'menu-{index}', turn, click(self.driver, item(current, 'menu')), 'root')
        child = self.checkpoint(f'terraform-{index}', turn, click(self.driver, item(root, 'header-5')), 'terraform')
        options = [row for row in child['locations']['elements'] if row.get('parent') == 'terraform' and
                   (row['label'] or '').startswith(command)]
        if len(options) != 1 or not options[0]['enabled']:
            raise ProtocolError(f'Original Classic did not enable the declared {command} row: {options}')
        return self.checkpoint(f'assigned-{index}', turn, click(self.driver, options[0]))


def capture(args, case, folder):
    spec = case['input']
    with ExitStack() as cleanup:
        observer = fixture.work.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = fixture.work.FormerVision()
        cleanup.callback(vision.vision.close)
        reader = menus.glyphs.IngameMenuVision()
        cleanup.callback(reader.vision.close)
        driver = cleanup.enter_context(closing(fixture.classic.ClassicDriver(args.assets, args.wine, folder)))
        source = fixture.prepare(driver, tuple(spec['technologies']))
        seed = fixture.setup(driver, observer, vision, folder)
        setup = fixture.ready(driver, vision, folder)
        actor = fixture.stock_worker(setup['moved'])
        route = Trace(driver, vision, reader, folder, actor['slot'], [actor['x'], actor['y']])
        moved = route.checkpoint('moved', 1)
        if moved['worker'] != actor:
            raise ProtocolError('Original Classic moved state changed before observing the work site')
        current = route.advance(2)
        commands = []
        for index, (command, limit) in enumerate(spec['orders']):
            if current['worker']['spent'] or current['selection'] != [1, route.slot]:
                current = route.advance(current['world']['turn'] + 1)
            before = current
            current = route.issue(command, index, current)
            assigned = current
            bit = WORK_BITS[command]
            existing = before['work_tile']['items'] & bit
            expected = 0 if command == 'REMOVE FUNGUS' else bit
            if existing == expected:
                raise ProtocolError(f'Original Classic work site already has the requested state for {command}')
            for _ in range(limit):
                if current['work_tile']['items'] & bit == expected and current['worker']['work'] == 0:
                    break
                current = route.advance(current['world']['turn'] + 1)
            else:
                raise ProtocolError(f'Original Classic {command} did not complete in the declared window')
            commands.append({'label': command, 'start': assigned['phase'], 'finish': current['phase'],
                             'ready': before['phase']})
        return dict(driver.metadata, contract=case['algorithm'], ocr_version=vision.vision.version,
                    ocr_model_sha256=vision.vision.model_sha256), {
                        'locations': {'size': list(fixture.VIEWPORT), 'space': VIEWPORT_SPACE},
                        'source': source, 'seed_readback': seed, 'opening': setup['opening']['world'],
                        'site': route.site, 'commands': commands, 'trace': route.rows,
                    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'artifacts'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if not request['cases'] or any(case not in probe_request(read_json(CASES))['cases'] for case in request['cases']):
        raise ProtocolError('Expected only the declared original Classic Former work cases')
    start = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Classic artifacts require an owner-only directory')
    results = []
    reference = None
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, observed = capture(args, case, folder)
        if reference is not None and reference != metadata:
            raise ProtocolError('Original Classic runtime or OCR provenance changed between cases')
        reference = metadata
        results.append({'id': case['id'], 'status': 'ok', 'output': observed})
    if start != fingerprint():
        raise ProtocolError('Original Classic Former recorder changed during capture')
    write_response(dict(reference, adapter_sha256=start), results)


if __name__ == '__main__':
    main()
