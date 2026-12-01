#!/usr/bin/env python3
"""Observe an original authored Super Former finishing a Condenser."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t950_soil_enricher_original as soil
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-condenser.json'
DOCUMENT = HERE / 'workshop-t950-condenser-contract.md'
SOIL_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t950-soil-enricher.json'
stock, original, prior = soil.source, soil.original, soil.prior
replay, campaign, paint, city, glyph = soil.replay, soil.campaign, soil.paint, soil.city, soil.glyph
SITE, SIZE, PREFIX_COUNT = soil.SITE, soil.SIZE, 8
BEGIN, END, CONDENSER_BIT = 956, 961, 0x400000
AREA = (SITE, [3, 37], [7, 37], [5, 35], [5, 39], [4, 36], [6, 36], [4, 38], [6, 38])
CLIMATE = ((6, 34, 97, 105), (5, 35, 98, 106), (7, 35, 98, 106), (9, 35, 98, 106), (4, 36, 98, 106),
           (6, 36, 97, 113), (8, 36, 98, 106), (3, 37, 97, 105), (5, 37, 98, 114), (7, 37, 97, 113),
           (9, 37, 97, 105), (4, 38, 98, 106), (6, 38, 97, 113), (8, 38, 97, 105), (5, 39, 97, 105),
           (7, 39, 97, 105), (9, 39, 97, 105), (6, 40, 97, 105))
WAVES = (*soil.WAVES[1:], ('uhq-power', 'society-power', 'energy-market'), ('society-power', 'energy-market'))
MARKETS = {959: 3079, 960: 3080}


def fingerprint():
    digest = sha256(soil.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SOIL_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(directory, spec):
    suite = read_json(soil.CASES)
    case, = suite['cases']
    if (spec['soil_case'], spec['soil_archive_sha256'], spec['source_save_sha256'], spec['shared_field_checkpoints'],
        spec['work_tile'], spec['starting_native_turn'], spec['ending_native_turn'], spec['condenser_item_bit']) != (
            case['id'], campaign.digest(SOIL_ARCHIVE), case['input']['source_save_sha256'], PREFIX_COUNT,
            SITE, BEGIN, END, CONDENSER_BIT):
        raise ProtocolError('Original TRACE950 Condenser case differs from the accepted branch source')
    archive = read_json(SOIL_ARCHIVE)
    if archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != soil.fingerprint():
        raise ProtocolError('Original TRACE950 Condenser requires the repeat-backed Soil Enricher source')
    private, birth = soil.sources(directory, case['input'])
    return private, birth, validate_observations(archive, suite)[case['id']]


def click(driver, point, control, xy):
    city.click(driver, point, control, xy)
    stock.preset.pointer.move(driver, [1000, 15])


def shared_route(driver, vision, reader, birth, baseline):
    prefix = stock.route(driver, vision)
    if prefix != birth['trace'] or stock.verify(prefix) != birth['outcome']:
        raise ProtocolError('Original TRACE950 Condenser did not reproduce the accepted birth route')
    first = len(prefix)

    def observe(phase, painter, turn, modal=0):
        return soil.observe(driver, vision, phase, painter, turn, modal=modal)

    click(driver, dict(prefix[-1]), 'close-city', (649, 523))
    current = observe('active-at-home', lambda image: soil.map_view(image, vision, BEGIN - 1, 'home'), BEGIN - 1)
    original.base.raw_key(driver, 'KP_Prior')
    current['input'] = {'control': 'keypad-northeast', 'key': 'KP_Prior'}
    current = observe('moved-northeast', lambda image: soil.map_view(image, vision, BEGIN - 1, 'moved'), BEGIN - 1)
    click(driver, current, 'turn-complete', (890, 583))
    for label in soil.WAVES[0]:
        current = observe(f'{BEGIN - 1}-{label}', lambda image: soil.notice(image, vision, label), BEGIN - 1, modal=1)
        click(driver, current, 'ok', (511, 432))
    current = observe('ready-to-work', lambda image: soil.map_view(image, vision, BEGIN, 'ready'), BEGIN)
    click(driver, current, 'map-menu', (60, 539))
    current = observe('map-menu', lambda image: soil.terrain_menu(image, vision, reader, False), BEGIN)
    click(driver, current, 'terraform', (27, 447))
    choice = observe('terraform-menu', lambda image: soil.terrain_menu(image, vision, reader, True), BEGIN, modal=1)
    observed, expected = vision.trace[first:], baseline['trace'][:PREFIX_COUNT]
    if observed[:-1] != expected[:-1] or choice != {key: value for key, value in expected[-1].items() if key != 'input'}:
        raise ProtocolError('Original TRACE950 Condenser shared field route differs before the measured choice')
    offer, = (row for row in choice['terrain_options'] if row['id'] == 'condenser')
    if offer != {'id': 'condenser', 'label': soil.CONDENSER, 'enabled': True}:
        raise ProtocolError('Original TRACE950 Condenser row lacks the verified available quote')
    return choice


def map_view(image, vision, turn, remaining):
    items, _ = stock.map_view(image, vision, turn + 2100, True)
    items.extend(stock.preset.artillery.menu_button(image, vision.vision))
    ink = stock.earlier.probe.UNIT_INK
    labels = [('unit-name', (12, 638, 138, 655), 'SUPER FORMERS'), ('unit-stats', (12, 654, 138, 669), '(0-1-1, SUPER)'),
              ('unit-home', (12, 668, 138, 682), 'RESPLENDENT OAK'),
              ('tile-elevation', (144, 621, 239, 637), 'ELEV: 244M'),
              ('tile-terrain', (144, 637, 239, 651), 'FLAT & RAINY' if remaining is None else 'FLAT & ARID'),
              ('tile-nutrient', (144, 651, 239, 666), 'NUTRIENT BONUS'),
              ('tile-farm', (144, 666, 240, 680), 'FARM,' if remaining is None else 'FARM')]
    if remaining is None:
        labels.extend((('unit-orders', (12, 695, 138, 709), 'NO ORDERS'),
                       ('tile-condenser', (144, 680, 240, 695), 'CONDENSER')))
        items.append(glyph(image, vision, 'unit-moves', (12, 682, 138, 696), (255, 0, 0), 'ALREADY MOVED'))
    else:
        readable = 'CONSTRUCT CONDENSE'
        if paint.text(image, (12, 696, 126, 709), ink, vision.vision) != readable:
            raise VisionError('Original TRACE950 Condenser order glyph differs')
        items.append(paint.element('unit-orders', 'text', None, paint.bounds(image, (12, 696, 139, 709), {ink}),
                                   'glyph-pixels', readable_prefix=readable))
        items.append(glyph(image, vision, 'turns-to-go', (10, 710, 134, 724), (255, 255, 0), f'TURNS TO GO: {remaining}'))
    for identity, area, label in labels:
        alternate = {'FARM,': 'FARM', '(0-1-1, SUPER)': '(0-1-1, SUPER}'}.get(label)
        items.append(glyph(image, vision, identity, area, ink, label, alternate=alternate))
    return items, {'painted_work_remaining': remaining}


def notice(image, vision, label, turn):
    if label != 'energy-market':
        return soil.notice(image, vision, label)
    deadline = MARKETS[turn]
    items = [paint.element('notice', 'dialog', 'Chief Economist',
                           paint.bounds(image, (168, 250, 856, 548), {(73, 108, 61)}), 'painted-outline'),
             glyph(image, vision, 'notice-title', (397, 260, 627, 282), paint.BLUE, 'CHIEF ECONOMIST', 'notice')]
    for index, line in enumerate(('CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE',
                                  'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS',
                                  f'BEFORE M.Y. {deadline}, WE WILL BE FORCE TO CAPITULATE!')):
        top = 289 + index * 20
        bounds = (384, top, 845, top + 23)
        actual = paint.text(image, bounds, paint.BLUE, vision.vision).replace('M.¥.', 'M.Y.').replace('FORCED TO', 'FORCE TO')
        if actual != line:
            raise VisionError('Original TRACE950 repeated energy-market notice text differs')
        items.append(paint.element(f'notice-line-{index}', 'text', None, paint.bounds(image, bounds, {paint.BLUE}),
                                   'glyph-pixels', 'notice'))
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (489, 423, 534, 441)))
    return items, {'notice': label, 'market_deadline_mission_year': deadline}


def terrain_sample(vision, point, previous_tiles):
    path = vision.directory / f"{point['id']}.private.json"
    receipt = read_json(path)
    raw = receipt['state']
    tiles = raw['world_tiles']['tiles']
    project = stock.hover.baseline.prior_case.flight.projection

    def position(xy):
        return project(xy, point['camera'], raw['native']['map']['width'])

    point['terrain_area'] = [{**soil.sensor.tile_state(raw, xy), 'tile_viewport_point': position(xy)} for xy in AREA]
    point['climate_changes'] = []
    point['condenser_item_bit_changes'] = []
    if previous_tiles is not None:
        for before, after in zip(previous_tiles, tiles, strict=True):
            xy = after[1:3]
            if before[:3] != after[:3]:
                raise ProtocolError('Original TRACE950 full map tile identity moved')
            if before[3] != after[3]:
                point['climate_changes'].append({'tile_xy': xy, 'tile_viewport_point': position(xy),
                                                 'before': before[3], 'after': after[3]})
            if (before[9] ^ after[9]) & CONDENSER_BIT:
                point['condenser_item_bit_changes'].append({'tile_xy': xy, 'tile_viewport_point': position(xy),
                                                            'before': before[9], 'after': after[9]})
    receipt['observation'] = point
    campaign.write_json(path, receipt)
    return tiles


def route(driver, vision, reader, birth, baseline):
    current = shared_route(driver, vision, reader, birth, baseline)
    first = len(vision.trace) - 1
    tiles = terrain_sample(vision, current, None)

    def observe(phase, painter, turn, modal=0):
        nonlocal tiles
        observed = soil.observe(driver, vision, phase, painter, turn, modal=modal)
        tiles = terrain_sample(vision, observed, tiles)
        return observed

    click(driver, current, 'condenser', (254, 271))
    current = observe('condenser-issued', lambda image: map_view(image, vision, BEGIN, 6), BEGIN)
    for turn, wave in enumerate(WAVES, BEGIN):
        click(driver, current, 'turn-complete', (890, 583))
        for label in wave:
            pending = observe(f'{turn}-{label}', lambda image: notice(image, vision, label, turn), turn, modal=1)
            click(driver, pending, 'ok', (511, 432))
        remaining = END - turn if turn + 1 < END else None
        phase = f'my{turn + 2101}' if remaining is not None else 'condenser-completed'
        current = observe(phase, lambda image: map_view(image, vision, turn + 1, remaining), turn + 1)
    return vision.trace[first:]


def verify(trace, birth):
    points = {row['id']: row for row in trace}
    start, finish = trace[0], trace[-1]
    work = [points[name] for name in ('condenser-issued', 'my3057', 'my3058', 'my3059', 'my3060', 'condenser-completed')]
    sequence = [(point['native_turn'], point['worker']['runtime_id'], point['worker']['order_code'],
                 point['worker']['movement_spent'], point['worker']['work'], point['painted_work_remaining']) for point in work]
    if sequence != [(956, 395, 16, 3, 4, 6), (957, 384, 16, 3, 8, 5), (958, 382, 16, 3, 12, 4),
                    (959, 379, 16, 3, 16, 3), (960, 378, 16, 3, 20, 2), (961, 378, 0, 3, 0, None)]:
        raise ProtocolError('Original TRACE950 Condenser order and worker progression differ')
    if (any(point['climate_changes'] or point['condenser_item_bit_changes'] for point in trace[:-1]) or
            tuple((*row['tile_xy'], row['before'], row['after']) for row in finish['climate_changes']) != CLIMATE or
            finish['condenser_item_bit_changes'] != [{'tile_xy': SITE, 'tile_viewport_point': [576, 288],
                                                     'before': 537957378, 'after': 542151682}]):
        raise ProtocolError('Original TRACE950 Condenser full-map completion changes differ')
    pending = points['960-energy-market']
    if ([unit for unit in pending['world']['native']['units'] if unit['order_code'] == 16] != [pending['worker']] or
            any(unit['order_code'] == 16 for unit in finish['world']['native']['units'])):
        raise ProtocolError('Original TRACE950 Condenser final native work actors differ')
    natal = birth['trace'][-1]
    for point in trace:
        worker = point['worker']
        selected = {'mode': 1, 'selected_native_slot': worker['runtime_id']} if point is start else {'mode': 0, 'selected_native_slot': -1}
        if (([worker['x'], worker['y']], point['work_site_unit_slots'], point['work_site_viewport_point'],
             point['capital'], point['native_design_registry'], point['world']['selection']) != (
                SITE, [worker['runtime_id']], [576, 288], natal['capital'], natal['native_design_registry'], selected) or
                point['all_faction_energy']['player:1'] != 0 or
                point['oak'] != {**natal['oak'], 'minerals': point['native_turn'] - BEGIN + 3} or
                point['oak_native_minerals'] != {**natal['oak_native_minerals'], 'minerals_stored': point['oak']['minerals']}):
            raise ProtocolError(f"Original TRACE950 Condenser location or unchanged city resource guard differs at {point['id']}")
    return {'constructed': 'Condenser', 'tile': SITE, 'work_site_viewport_point': finish['work_site_viewport_point'],
            'viewport_size': SIZE, 'displayed_estimate_turns': 6, 'ordinary_turn_advances_after_assignment': END - BEGIN,
            'native_climate_cells_changed': len(finish['climate_changes']), 'completed_worker': finish['worker']}


def capture(args, spec, directory):
    (save, session, primary), birth, baseline = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 Condenser replay')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = stock.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader = soil.menus.glyphs.IngameMenuVision()
        cleanup.callback(reader.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 stock runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE950 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE950 has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        expected = spec['source_save_sha256']
        replay.private_source(copied, expected)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, stock.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != birth['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, reader, birth, baseline)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = stock.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        if {**comparison, 'tiles_exact': observed['world_tiles'] == primary['world_tiles']} != birth['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        outcome = verify(trace, birth)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'replayed_birth_checkpoints': [row['id'] for row in birth['trace']],
                  'replayed_field_checkpoints': [row['id'] for row in baseline['trace'][:PREFIX_COUNT]],
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=expected, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE950 Condenser case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 Condenser adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 Condenser failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
