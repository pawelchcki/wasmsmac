#!/usr/bin/env python3
"""Replay an original Hab Complex purchase, installation and first observed city growth."""

import argparse
from contextlib import ExitStack, closing
import re
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_rover_formers_original as rover
from state_trace import ai_late_recycling_tanks_original as city, ai_late_hab_complex_contract as contract
from ui.vision import VisionError

original, prior, campaign, paint, shared = rover.original, rover.prior, rover.campaign, rover.paint, contract.shared


def fingerprint():
    digest = sha256(rover.fingerprint().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    save, source, seal = (fixture[key] for key in ('save', 'campaign', 'primary_seal'))
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-630.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2731 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late Hab Complex source identity differs')
    manifest = read_json(private(folder / seal['name'], seal['sha256']))
    initial = {save['name']: save['sha256'], 'save-630.private.json': save['receipt_sha256'],
               'session.private.json': source['session_sha256'], 'my2731.private.json': fixture['primary_world_sha256']['2731']}
    if any(manifest['files'][name]['sha256'] != digest for name, digest in initial.items()):
        raise ProtocolError('Original late Hab Complex starting seal differs')
    for name, digest in fixture['primary_modal_receipts'].items():
        private(folder / name, digest)
    worlds = {int(year): read_json(private(folder / f'my{year}.private.json', digest))['state']
              for year, digest in fixture['primary_world_sha256'].items()}
    return path, session, worlds


def load(driver, vision, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, frame, 45, 1)
    backdrop = prior.screenshot(frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, vision)
    stem = paint.text(image, (383, 232, 445, 245), paint.NAVY, vision.vision, compact=True)
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem not in ('TRACE630',):
        raise VisionError('Original Load does not visibly select the sole verified TRACE630.SAV')
    selected = [paint.element('selector', 'dialog', 'Load', paint.shell(image, backdrop, (327, 131, 703, 565)),
                              'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != 'MISSION YEAR 2731':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    loaded = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return loaded, {'fresh_native_turn': fresh['turn'], 'requested_year': 2731,
                    'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                    'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def city_view(image, vision, phase):
    items = [prior.glyph(image, vision, 'title', (394, 584, 632, 617), (16, 228, 0), "GAIA’S LANDING",
                         alternate="GAIA'S LANDING")]
    for name, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    facilities = (('headquarters', 'HEADQUARTERS', 119, 137), ('recycling-tanks', 'RECYCLING TANKS', 137, 153))
    if phase in ('installed', 'grown'):
        facilities += (('hab-complex-installed', 'HAB COMPLEX', 153, 170),)
    for identity, caption, top, bottom in facilities:
        items.append(prior.glyph(image, vision, identity, (716, top, 845, bottom), (59, 111, 128), caption))
    label = ('ROVER FORMERS' if phase == 'city-initial' else 'STOCKPILE' if phase in ('installed', 'grown') else 'HAB COMPLEX')
    foreground = (53, 61, 115) if phase == 'city-initial' else (235, 235, 235)
    items.append(prior.glyph(image, vision, 'current-project-label', (10, 637, 136, 655), foreground, label))
    return items, {}


def catalogue(image, vision, driver, expected):
    options, selected, total = rover.native_catalogue(driver)
    if selected != expected or options[18] != contract.FACILITY_ID:
        raise VisionError('Original Hab Complex production card focus has not settled')
    elements = []
    for index, native_id in enumerate(options):
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        identity = 'hab-complex' if index == 18 else f'option-{index}'
        label = 'Hab Complex' if index == 18 else None
        ink = (x + 3, y + 5, right - 2, y + 23)
        elements.append(paint.element(identity, 'option', label, paint.bounds(image, area, city.picker.CARD_EDGE),
                                      'painted-frame', native_id=native_id, selected=index == selected))
        if label:
            elements.append(prior.glyph(image, vision, f'{identity}-label', ink, (232, 212, 140), 'HAB COMPLEX',
                                        alternate='HAH COMPLEX', parent=identity))
        else:
            title_colors = city.picker.TITLE_COLORS | {(218, 134, 119)}
            elements.append(paint.element(f'{identity}-label', 'text', None, paint.bounds(image, ink, title_colors),
                                          'glyph-pixels', identity))
    if selected == 18:
        area = city.naval.native_cell_region(18)
        elements.append(paint.element('hab-focus-outline', 'selection-highlight', 'Hab Complex',
                                      paint.bounds(image, area, {city.naval.WHITE}), 'painted-highlight', 'hab-complex'))
    for name, face in city.picker.FOOTER:
        x, y, right, bottom = face
        elements.extend(city.control(image, vision, name, name.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return elements, {'catalogue': {'count': total, 'visible_count': len(options), 'selected': selected}}


def quote_view(image, vision, selected):
    items = [prior.glyph(image, vision, 'title', (395, 296, 634, 321), paint.BLUE, 'OPERATIONS DIRECTOR')]
    first, second = ((208, 323, 816, 345), (208, 345, 816, 369))
    line, reserve = (paint.text(image, region, paint.BLUE, vision.vision) for region in (first, second))
    numbers = re.search(r'HAB COMPLEX RAPIDLY AT AN ENERGY COST OF (\d+)\. WE HAVE$', line)
    held = re.fullmatch(r'(\d+) ENERGY CREDITS IN RESERVE\.', reserve)
    if not numbers or not held:
        raise VisionError('Original Hab Complex full Hurry quote is incomplete')
    for idx, (region, text) in enumerate(((first, line), (second, reserve)), 1):
        items.append(prior.glyph(image, vision, f'quote-{idx}', region, paint.BLUE, text))
    choices = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {numbers[1]} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    for i, (identity, label) in enumerate(choices):
        y = 376 + i * 22
        active = image.getpixel((800, y + 8)) in city.locator.SELECTED
        if active != (i == selected):
            raise VisionError('Original Hab Complex Hurry selection has not settled')
        items.extend(city.control(image, vision, identity, label, (210, y, 812, y + 22),
                                  (216, y + 2, 480, y + 19), selected=active))
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': int(numbers[1]), 'reserve': int(held[1])}}


def capital_notice(image, vision, title, first_line, second_line=None):
    caption = prior.glyph(image, vision, 'title', (420, 259, 610, 283), paint.BLUE, title)
    first = prior.glyph(image, vision, 'notice', (380, 286, 843, 310), paint.BLUE, first_line,
                        alternate=first_line.replace('’', "'"))
    items = [caption, first]
    if second_line:
        items.append(prior.glyph(image, vision, 'notice-line-2', (380, 310, 843, 333), paint.BLUE, second_line))
    for identity, text, y in (('zoom', 'ZOOM TO BASE CONTROL', 420), ('proceed', 'PROCEED', 442)):
        items.extend(city.control(image, vision, identity, text, (181, y - 1, 841, y + 22), (185, y + 2, 421, y + 18),
                                  selected=image.getpixel((785, y + 10)) in paint.SELECTED_FILL))
    items.append(prior.glyph(image, vision, 'popup-label', (193, 474, 505, 490), paint.BLACK, 'DON’T SHOW AS POPUP'))
    items.extend(city.control(image, vision, 'ok', 'OK', (513, 470, 840, 494), (651, 475, 699, 489)))
    return items


class HabVision(rover.RoverVision):
    def __init__(self, path, fixture, menu):
        super().__init__(path, fixture, menu)
        self.pending_technology = False

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        queue, = (row for row in world['queues'] if row['base_slot'] == 0)
        capital = raw['bases'][0]
        if (queue['owner'], queue['tile']) != (1, contract.TILE):
            raise ProtocolError('Original Hab Complex city identity differs')
        with closing(original.NativeMemory(driver)) as memory:
            address = memory.address(city.facility.production.BASE_TABLE)
            base = city.growth.decode_base(memory.read(address, city.facility.production.BASE_STRIDE))
            bits = memory.read(address + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
            installed = [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]
            facility = memory.text(memory.image_word(city.facility.opening.FACILITY_DEFINITIONS + contract.FACILITY_ID * city.facility.FACILITY_STRIDE))
        credits = city.energy.balances(driver)
        if controller.raw() != raw or facility != 'Hab Complex':
            raise ProtocolError('Original Hab Complex world or facility definition differs')
        factions = [{'native_slot': player['id'], 'alive': player['alive'], 'is_human': player['is_human']} for player in raw['players']]
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'city': {'native_slot': 0, 'owner_slot': queue['owner'], 'tile_xy': queue['tile'], 'project': queue['project'],
                          'minerals': queue['minerals'], 'waiting': queue['waiting'], 'nutrients': capital['raw_nutrients'],
                          'population': capital['population'], 'workers': capital['workers'], 'specialists': capital['specialists'],
                          'worked_mask': capital['worked_mask']},
                 'facilities': installed, 'gaian_credits': credits['player:1'], 'factions': factions,
                 'nutrient_surplus': base['nutrient_surplus'], 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'observation': point, 'faction_credits': credits,
                                                                'capital_resources': base})
        self.trace.append(point)
        print(f"Observed original {key}: {raw['turn']}, capital={point['city']}, facilities={installed}",
              file=sys.stderr, flush=True)
        return point

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        notices = (('build-notice', 'OPERATIONS DIRECTOR', 'GAIA’S LANDING BUILDS HAB COMPLEX.', None),
                   ('growth-riot', 'PSYCH CHAPLAIN', 'DRONE RIOTS AT GAIA’S LANDING! NON-ESSENTIAL BASE FUNCTIONS',
                    'SUSPENDED.'))
        for key, title, first, second in notices:
            try:
                items = capital_notice(rgb, self, title, first, second)
            except VisionError:
                continue
            if any(point['id'] == key for point in self.trace):
                raise ProtocolError('Original Hab Complex notice stayed open after measured OK')
            if not next(item['selected'] for item in items if item['id'] == 'zoom'):
                raise ProtocolError('Original Hab Complex notice changed its default Zoom choice')
            rgb.save(self.path / f'{key}.png')
            point = self.record(driver, key, items, {})
            city.click(driver, point, 'ok', (676, 482))
            return True
        return super().close_known_prompt(driver, rgb)


def run_route(driver, vision, controller):
    observe = vision.measured
    vision.map(driver, 'loaded', 2731)
    original.base.raw_key(driver, 'ctrl+b')
    point = observe(driver, 'locator', lambda image: city.locator_view(image, vision))
    city.click(driver, point, 'gaia', (206, 301))
    point = observe(driver, 'locator-selected', lambda image: city.locator_view(image, vision))
    city.click(driver, point, 'zoom', (567, 354))
    point = observe(driver, 'city-initial', lambda image: city_view(image, vision, 'city-initial'))
    city.click(driver, point, 'change', (187, 724))
    point = observe(driver, 'picker', lambda image: catalogue(image, vision, driver, 5))
    city.click(driver, point, 'hab-complex', (647, 447))
    point = observe(driver, 'hab-highlighted', lambda image: catalogue(image, vision, driver, 18))
    city.click(driver, point, 'ok', (561, 515))
    point = observe(driver, 'hab-queued', lambda image: city_view(image, vision, 'hab-queued'))
    city.click(driver, point, 'hurry', (187, 743))
    point = observe(driver, 'hurry-quote', lambda image: quote_view(image, vision, 0))
    city.click(driver, point, 'spend', (510, 408))
    point = observe(driver, 'hurry-selected', lambda image: quote_view(image, vision, 1))
    city.click(driver, point, 'ok', (510, 460))
    observe(driver, 'hurry-paid', lambda image: city_view(image, vision, 'hurry-paid'))
    original.base.raw_key(driver, 'Escape')
    vision.map(driver, 'before-turn', 2731)
    prior.advance(driver, vision, vision.path, controller, 2732)
    observe(driver, 'installed', lambda image: city_view(image, vision, 'installed'))
    original.base.raw_key(driver, 'Escape')
    vision.map(driver, 'growth-before-turn', 2732)
    prior.advance(driver, vision, vision.path, controller, 2733)
    observe(driver, 'grown', lambda image: city_view(image, vision, 'grown'))


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = HabVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late Hab Complex runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original late Hab Complex game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original late Hab Complex map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != references[2731]['native']:
            raise ProtocolError('Original late Hab Complex reloaded a different native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        run_route(driver, vision, controller)
        comparisons = {}
        for year, reference in references.items():
            phase = 'loaded' if year == 2731 else 'installed'
            observed = read_json(folder / f'{phase}.private.json')['state']
            comparisons[phase] = {'comparison': shared.comparison(shared.comparable_world(reference), shared.comparable_world(observed)),
                                  'changed_tiles': shared.changed_tiles(reference['world_tiles'], observed['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', comparisons)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original late Hab Complex requires its declared owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Solar Collector replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late Hab Complex artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Hab Complex trace: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original Hab Complex observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
