#!/usr/bin/env python3
"""Observe an original authored Super Former finishing a Soil Enricher."""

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
from state_trace import thorny_vineyard_sensor_original as sensor
from state_trace import workshop_t950_super_former_stock_original as source
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-soil-enricher.json'
DOCUMENT = HERE / 'workshop-t950-soil-enricher-contract.md'
SOURCE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t950-super-former-stock.json'
HOME, SITE = [4, 38], [5, 37]
BEGIN, END, ENRICHER_BIT = 955, 959, 0x80000
SOIL, CONDENSER = 'CONSTRUCT SOIL ENRICHER (4 TURNS)', 'CONSTRUCT CONDENSER (6 TURNS)'
SIZE, original, prior = source.SIZE, source.original, source.prior
replay, campaign, paint, city, glyph = source.replay, source.campaign, source.paint, source.city, source.glyph
menus = sensor.rover.menus
WAVES = (
    ('uhq-power', 'society-power', 'energy-market'),
    ('uhq-power',),
    ('society-power',),
    ('uhq-power', 'society-power'),
)


def fingerprint():
    digest = sha256(source.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SOURCE_ARCHIVE, Path(sensor.__file__), Path(menus.__file__),
                 Path(menus.glyphs.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(source.CASES)
    case, = suite['cases']
    if (spec['birth_case'], spec['birth_archive_sha256'], spec['source_save_sha256'], spec['home_tile'], spec['work_tile'],
        spec['starting_native_turn'], spec['ending_native_turn'], spec['soil_enricher_item_bit']) != (
            case['id'], campaign.digest(SOURCE_ARCHIVE), case['input']['save']['sha256'], HOME, SITE, BEGIN, END,
            ENRICHER_BIT):
        raise ProtocolError('Original TRACE950 Soil Enricher source differs from the accepted birth route')
    archive = read_json(SOURCE_ARCHIVE)
    if archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != source.fingerprint():
        raise ProtocolError('Original TRACE950 Soil Enricher requires the repeat-backed source adapter and birth evidence')
    return source.sources(folder, case['input']), validate_observations(archive, suite)[case['id']]


def terrain_menu(image, vision, reader, submenu):
    if submenu:
        observation = menus.observe(image, reader)
        headers, root, child = observation['headers'], observation['menu_bounds'], observation['child']
        if not child or child['parent_index'] != 5 or len(child['rows']) != 34:
            raise VisionError('Original TRACE950 Terraform submenu and list have not settled')
    else:
        raw = reader.headers(image)
        if len(raw) != 9 or any(row['active'] for row in raw):
            raise VisionError('Original TRACE950 Terraform entry menu is not open')
        headers, child = menus.header_locations(image, raw), None
        root = paint.bounds(image, (4, 345, 134, 512), menus.HEADER_BACKGROUND)
    items = [paint.element('main-menu', 'panel', 'Menu', root, 'painted-frame')]
    for row in headers:
        identity = 'terraform' if row['index'] == 5 else f"menu-{row['index']}"
        items.extend((paint.element(identity, 'option', row['label'], row['bounds'], 'painted-control', 'main-menu',
                                    selected=row['active']),
                      paint.element(identity + '-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', identity)))
    advice = sensor.tutorial_paint(image, vision, False)
    if not child:
        return [*items, *advice], {'tutorial': 'mineral-production-advice'}
    clipped = {'minerals-advice', 'minerals-advice-line-1', 'minerals-advice-line-2'}
    items.extend({**element, 'clipped': True} if element['id'] in clipped else element for element in advice)
    items.append(paint.element('terrain-submenu', 'panel', 'Terraform', child['bounds'], 'painted-control', 'terraform'))
    options = []
    for row in child['rows']:
        label = row.get('label')
        identity = {SOIL: 'soil-enricher', CONDENSER: 'condenser'}.get(label, f"terrain-{row['index']}")
        if not label:
            items.append(paint.element(identity, 'separator', None, row['bounds'], 'painted-control', 'terrain-submenu'))
            continue
        enabled = row['tone'] == 'light'
        options.append({'id': identity, 'label': label, 'enabled': enabled})
        items.extend((paint.element(identity, 'option', label, row['bounds'], 'painted-control', 'terrain-submenu',
                                    enabled=enabled),
                      paint.element(identity + '-label', 'text', label, row['glyph_bounds'], 'glyph-pixels', identity)))
        ink = row['right_glyph_bounds']
        shortcut = {SOIL: 'F', CONDENSER: 'N'}.get(label)
        if shortcut:
            color = next(color for color, tone in menus.glyphs.IngameMenuVision.FONTS.items() if tone == row['tone'])
            if not enabled or ink is None or paint.text(image, tuple(ink), color, vision.vision, compact=True) != shortcut:
                raise VisionError('Original TRACE950 advanced terrain control differs')
        if ink is not None:
            items.append(paint.element(identity + '-shortcut', 'text', shortcut, ink, 'glyph-pixels', identity))
    if not {SOIL, CONDENSER}.issubset({option['label'] for option in options}):
        raise VisionError('Original TRACE950 advanced terrain controls are absent')
    return items, {'terrain_options': options, 'tutorial': 'mineral-production-advice'}


def map_view(image, vision, turn, stage, remaining=None):
    items, _ = source.map_view(image, vision, turn + 2100, True)
    items.extend(source.preset.artillery.menu_button(image, vision.vision))
    if stage == 'ready':
        return [*items, *sensor.tutorial_paint(image, vision, False)], {'tutorial': 'mineral-production-advice'}
    if stage == 'moved':
        return items, {}
    ink = source.earlier.probe.UNIT_INK
    labels = [('unit-name', (12, 638, 138, 655), 'SUPER FORMERS'), ('unit-stats', (12, 654, 138, 669), '(0-1-1, SUPER)'),
              ('unit-home', (12, 668, 138, 682), 'RESPLENDENT OAK'),
              ('tile-elevation', (144, 621, 239, 637), 'ELEV: 248M' if stage == 'home' else 'ELEV: 244M'),
              ('tile-terrain', (144, 637, 239, 651), 'FLAT & ARID'),
              ('tile-nutrient', (144, 651, 239, 666), 'NUTRIENT BONUS'),
              ('tile-improvement', (144, 666, 240, 680), 'SOIL ENRICHER' if stage == 'enriched' else 'FARM')]
    if remaining is None:
        labels.append(('unit-orders', (12, 695, 138, 709), 'NO ORDERS'))
        move_label = 'MOVES: 1' if stage == 'home' else 'ALREADY MOVED'
        items.append(glyph(image, vision, 'unit-moves', (12, 682, 138, 696), ink if stage == 'home' else (255, 0, 0),
                           move_label))
    else:
        labels.extend((('unit-order-1', (12, 696, 138, 709), 'CONSTRUCT SOIL'),
                       ('unit-order-2', (12, 710, 138, 723), 'ENRICHER')))
        items.append(glyph(image, vision, 'turns-to-go', (10, 724, 134, 738), (255, 255, 0), f'TURNS TO GO: {remaining}'))
    for identity, area, label in labels:
        alternate = {'SOIL ENRICHER': 'SAIL ENRICHER', '(0-1-1, SUPER)': '(0-1-1, SUPER}'}.get(label)
        items.append(glyph(image, vision, identity, area, ink, label, alternate=alternate))
    return items, {'painted_work_remaining': remaining}


def notice(image, vision, label):
    if label != 'energy-market':
        return source.notice(image, vision, label)
    items = [paint.element('notice', 'dialog', 'Chief Economist',
                           paint.bounds(image, (168, 250, 856, 548), {(73, 108, 61)}), 'painted-outline'),
             glyph(image, vision, 'notice-title', (397, 260, 627, 282), paint.BLUE, 'CHIEF ECONOMIST', 'notice')]
    lines = ('CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE',
             'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS',
             'BEFORE M.Y. 3075, WE WILL BE FORCE TO CAPITULATE!')
    for index, line in enumerate(lines):
        top = 289 + index * 20
        bounds = (384, top, 845, top + 23)
        actual = paint.text(image, bounds, paint.BLUE, vision.vision)
        if actual not in {line, line.replace('FORCE TO', 'FORCED TO')}:
            raise VisionError('Original TRACE950 energy-market notice text differs')
        items.append(paint.element(f'notice-line-{index}', 'text', None, paint.bounds(image, bounds, {paint.BLUE}),
                                   'glyph-pixels', 'notice'))
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (489, 423, 534, 441)))
    return items, {'notice': label, 'market_deadline_mission_year': 3075}


def observe(driver, vision, phase, painter, turn, modal=0):
    point = vision.observe(driver, phase, painter, modal=modal, turn=turn, project=True)
    private = vision.directory / f'{phase}.private.json'
    receipt = read_json(private)
    raw = receipt['state']
    workers = [actor for actor in raw['native']['units'] if (actor['owner'], actor['prototype_id']) == (1, source.NEW)]
    if len(workers) != 1 or workers[0]['home_base_id'] != source.OAK or workers[0]['damage'] != 0:
        raise ProtocolError(f'Original TRACE950 worker identity differs at {phase}')
    point['worker'] = workers[0]
    point['home_tile'] = sensor.tile_state(raw, HOME)
    point['work_tile'] = sensor.tile_state(raw, SITE)
    point['work_site_unit_slots'] = [actor['runtime_id'] for actor in raw['native']['units'] if
                                      [actor['x'], actor['y']] == SITE]
    project = source.hover.baseline.prior_case.flight.projection
    point['work_site_viewport_point'] = project(SITE, point['camera'], raw['native']['map']['width'])
    receipt['observation'] = point
    campaign.write_json(private, receipt)
    return point


def route(driver, vision, reader, accepted):
    prefix = source.route(driver, vision)
    if prefix != accepted['trace'] or source.verify(prefix) != accepted['outcome']:
        raise ProtocolError('Original TRACE950 Soil Enricher did not reproduce the accepted birth route')
    first = len(prefix)

    def click(point, control, xy):
        city.click(driver, point, control, xy)
        source.preset.pointer.move(driver, [1000, 15])

    def map_point(phase, turn, stage, remaining=None):
        return observe(driver, vision, phase, lambda image: map_view(image, vision, turn, stage, remaining), turn)

    def advance(point, step):
        turn = BEGIN + step
        click(point, 'turn-complete', (890, 583))
        for label in WAVES[step]:
            pending = observe(driver, vision, f'{turn}-{label}', lambda image: notice(image, vision, label), turn, modal=1)
            click(pending, 'ok', (511, 432))

    # Keep the accepted prior checkpoint and its action list unchanged.
    click(dict(prefix[-1]), 'close-city', (649, 523))
    current = map_point('active-at-home', BEGIN, 'home')
    if (current['worker'], current['work_site_unit_slots'], current['work_site_viewport_point']) != (
            accepted['outcome']['first_actor'], [], [576, 288]):
        raise ProtocolError('Original TRACE950 northeast field anchor or initial worker differs')
    original.base.raw_key(driver, 'KP_Prior')
    current['input'] = {'control': 'keypad-northeast', 'key': 'KP_Prior'}
    current = map_point('moved-northeast', BEGIN, 'moved')
    advance(current, 0)
    current = map_point('ready-to-work', BEGIN + 1, 'ready')
    if current['world']['selection'] != {'mode': 1, 'selected_native_slot': current['worker']['runtime_id']}:
        raise ProtocolError('Original TRACE950 field worker is not the selected actor')
    click(current, 'map-menu', (60, 539))
    current = observe(driver, vision, 'map-menu', lambda image: terrain_menu(image, vision, reader, False), BEGIN + 1)
    click(current, 'terraform', (27, 447))
    current = observe(driver, vision, 'terraform-menu', lambda image: terrain_menu(image, vision, reader, True),
                      BEGIN + 1, modal=1)
    click(current, 'soil-enricher', (254, 31))
    current = map_point('soil-enricher-issued', BEGIN + 1, 'working', 4)
    for step, remaining in enumerate((3, 2), 1):
        advance(current, step)
        current = map_point(f'my{BEGIN + 2101 + step}', BEGIN + 1 + step, 'working', remaining)
    advance(current, 3)
    map_point('soil-enricher-completed', END, 'enriched')
    return vision.trace[first:]


def verify(trace, accepted):
    points = {row['id']: row for row in trace}
    start, move, ready, menu, terraform, issued, progress1, progress2, complete = (points[name] for name in (
        'active-at-home', 'moved-northeast', 'ready-to-work', 'map-menu', 'terraform-menu',
        'soil-enricher-issued', 'my3057', 'my3058', 'soil-enricher-completed'))
    idle = {'mode': 0, 'selected_native_slot': -1}
    selected = {'mode': 1, 'selected_native_slot': 395}
    if ([point['world']['selection'] for point in (start, move, ready, menu, terraform, issued, progress1, progress2, complete)]
            != [selected, idle, selected, selected, selected, idle, idle, idle, idle] or
            ready['world'] != menu['world'] or
            terraform['world'] != {**menu['world'], 'diplomacy': {**menu['world']['diplomacy'], 'modal': 1}}):
        raise ProtocolError('Original TRACE950 field selection or Terraform focus differs')
    steps = (start, move, ready, issued, progress1, progress2, complete)
    if [(point['worker']['runtime_id'], point['worker']['order_code'], point['worker']['movement_spent'],
         point['worker']['work']) for point in steps] != [(395, 0, 0, 0), (395, 0, 3, 0), (395, 0, 0, 0),
                                                         (395, 5, 3, 4), (384, 5, 3, 8), (382, 5, 3, 12), (379, 0, 3, 0)]:
        raise ProtocolError('Original TRACE950 Soil Enricher worker progression differs')
    original_work = start['work_tile']
    moved_work = move['work_tile']
    finished_work = complete['work_tile']
    if ((original_work['items'], moved_work['items'], finished_work['items']) != (537957376, 537957378, 538481666) or
            (moved_work['items'] ^ finished_work['items']) != ENRICHER_BIT or
            any(point['work_tile'] != moved_work for point in trace[1:-1])):
        raise ProtocolError('Original TRACE950 Soil Enricher terrain progression differs')
    natal = accepted['trace'][-1]
    for point in trace:
        worker = point['worker']
        if (([worker['x'], worker['y']], point['home_tile'], point['oak_viewport_point'], point['work_site_viewport_point'],
             point['capital'], point['native_design_registry']) !=
                (HOME if point is start else SITE, start['home_tile'], [528, 312], [576, 288], natal['capital'],
                 natal['native_design_registry']) or
                point['work_site_unit_slots'] != ([] if point is start else [worker['runtime_id']]) or
                point['all_faction_energy']['player:1'] != 0 or
                point['oak'] != {**natal['oak'], 'minerals': point['native_turn'] - BEGIN + 2} or
                point['oak_native_minerals'] != {**natal['oak_native_minerals'], 'minerals_stored': point['oak']['minerals']}):
            raise ProtocolError(f"Original TRACE950 field identity or unchanged resource guard differs at {point['id']}")
    return {'constructed': 'Soil Enricher', 'tile': SITE, 'work_site_viewport_point': complete['work_site_viewport_point'],
            'displayed_estimate_turns': 4, 'ordinary_turn_advances_after_assignment': END - issued['native_turn'],
            'first_work_items': moved_work['items'], 'finished_items': finished_work['items'],
            'completed_worker': complete['worker'], 'work_order': issued['worker']['order_code']}


def capture(args, spec, directory):
    (save, session, primary), accepted = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 Soil Enricher replay')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = source.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader = menus.glyphs.IngameMenuVision()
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
        _, loaded = prior.load(driver, vision, directory, copied, source.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != accepted['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, reader, accepted)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = source.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        tiles_exact = observed['world_tiles'] == primary['world_tiles']
        if {**comparison, 'tiles_exact': tiles_exact} != accepted['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        outcome = verify(trace, accepted)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'replayed_birth_checkpoints': [row['id'] for row in accepted['trace']],
                  'trace': trace, 'outcome': {'viewport_size': SIZE, **outcome}}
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
        raise ProtocolError('Undeclared original TRACE950 Soil Enricher case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 Soil Enricher adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 Soil Enricher failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
