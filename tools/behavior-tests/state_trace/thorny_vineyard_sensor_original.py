#!/usr/bin/env python3
"""Replay original funded BR641 Rover Formers from first birth into actual Sensor Array work."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import thorny_vineyard_funded_production_original as funded
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/thorny-vineyard-sensor.json'
DOCUMENT = HERE / 'thorny-vineyard-sensor-contract.md'
SOURCE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-thorny-vineyard-funded-production.json'
original, prior, replay, campaign, paint = funded.original, funded.prior, funded.replay, funded.campaign, funded.paint
organic, city = funded.organic, funded.city
rover, glyph = organic.rover, organic.glyph
SIZE, SITE, DESIGN = funded.SIZE, funded.SITE, funded.DESIGN
TARGET = [37, 37]
FRESH_DESTINATION = [9, 33]
PRIMARY_DESTINATION = [4, 38]
SENSOR = 0x80000000
ORDER = 13
NATIVE_TURN = 644
SLOTS = list(range(136, 145))
DESIGNS = {0: 3, 1: 1, 65: 5}
PHASES = ('born', 'moved-west', 'game-menu', 'terraform-menu', 'sensor-issued', 'cityless-next-turn')


def fingerprint():
    digest = sha256(funded.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SOURCE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    funded_suite = read_json(funded.CASES)
    funded_case, = funded_suite['cases']
    if (spec['funded_case'], spec['funded_archive_sha256'], spec['save_sha256'], spec['birth_tile'],
            spec['work_tile'], spec['starting_native_turn'], spec['ending_native_turn'], spec['sensor_item_bit']) != (
            funded_case['id'], campaign.digest(SOURCE_ARCHIVE), funded_case['input']['save_sha256'], SITE, TARGET,
            NATIVE_TURN, NATIVE_TURN + 1, SENSOR):
        raise ProtocolError('Original Thorny Vineyard field case differs from the verified funded source')
    funded_archive = read_json(SOURCE_ARCHIVE)
    snapshot = validate_observations(funded_archive, funded_suite)[funded_case['id']]
    if funded_archive['repeat'] != 2:
        raise ProtocolError('Original Thorny Vineyard field case requires the exact funded source')
    fixture, organic_record = funded.source_fixture(funded_case['input'])
    originals = organic.source_inputs(folder, fixture)
    previous = {name: read_json(replay.private_source(folder / name, digest))
                for name, digest in spec['primary_worlds'].items()}
    return funded_case['input'], snapshot, fixture, organic_record, originals, previous


def tutorial_paint(image, vision, founding):
    tip = 'founding-advice' if founding else 'minerals-advice'
    if founding:
        outer = (386, 626, 1009, 756)
        faces = [((395, 723, 696, 747), (450, 728, 633, 743)),
                 ((698, 723, 1001, 747), (742, 728, 945, 743))]
    else:
        outer = (11, 626, 695, 756)
        faces = [((22, 723, 352, 747), (91, 728, 284, 743)),
                 ((354, 723, 685, 747), (422, 728, 613, 743))]
    x, _, right, _ = outer
    items = [paint.element(tip, 'panel', 'Colony Pod placement advice' if founding else 'Mineral production advice',
                           paint.bounds(image, outer, {(13, 18, 15)}), 'painted-surface')]
    for index, y in enumerate((657, 677, 697), 1):
        area = (x + 12, y - 1, right - 10, y + 15)
        items.append(paint.element(f'{tip}-line-{index}', 'text', None, paint.bounds(image, area, {paint.BLUE}),
                                   'glyph-pixels', tip))
    for (identity, label), (face, area) in zip((('dont-show', 'DON’T SHOW AGAIN'), ('close-tip', 'CLOSE')),
                                              faces, strict=True):
        items.extend((
            paint.element(identity, 'button', label, paint.bounds(image, face, paint.spatial.CONTROL_FILL),
                          'painted-control', tip),
            glyph(image, vision, identity + '-label', area, paint.BLACK, label, identity),
        ))
    return items


def map_view(image, vision, phase):
    hud = organic.accepted.hud
    if phase == 'cityless-next-turn':
        items = [
            paint.element('turn-complete', 'button', 'Turn Complete',
                          paint.bounds(image, (780, 569, 1019, 598), {hud.ORANGE_TEXT}), 'painted-outline'),
            glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), hud.ORANGE_TEXT, 'TURN COMPLETE',
                  'turn-complete'),
        ]
        for identity, area, label, alternate in (
                ('unit-name', (30, 640, 111, 651), 'COLONY POD', 'COLONY POX'),
                ('unit-stats', (12, 652, 123, 667), '(0-1-1)', None),
                ('unit-home', (12, 668, 112, 679), 'INDEPENDENT', 'INDEOENDENT'),
                ('unit-moves', (12, 681, 112, 695), 'MOVES: 1', None),
                ('unit-orders', (12, 696, 112, 708), 'NO ORDERS', None)):
            items.append(glyph(image, vision, identity, area, organic.accepted.UNIT_INK, label, alternate=alternate))
        items.extend(tutorial_paint(image, vision, True))
        return items, {'painted_tutorial': 'founding-advice'}
    items, _ = organic.map_view(image, vision, 'other', 2744)
    if phase == 'moved-west':
        items.extend(tutorial_paint(image, vision, False))
        return items, {'painted_tutorial': 'minerals-advice'}
    for identity, area, label, color in (
            ('unit-name', (9, 643, 130, 656), 'ROVER FORMERS', organic.accepted.UNIT_INK),
            ('unit-home', (9, 667, 130, 680), 'THORNY VINEYARD', organic.accepted.UNIT_INK),
            ('unit-order-part-1', (11, 698, 130, 711), 'CONSTRUCT SENSOR', organic.accepted.UNIT_INK),
            ('unit-order-part-2', (11, 712, 130, 724), 'ARRAY', organic.accepted.UNIT_INK),
            ('turns-remaining', (8, 725, 130, 739), 'TURNS TO GO: 4', (255, 255, 0))):
        items.append(glyph(image, vision, identity, area, color, label))
    return items, {'painted_work_remaining': 4}


def gameplay_menu(image, reader, submenu):
    items, _ = rover.menu_view(image, reader, submenu)
    if not submenu:
        return items, {}
    cursor, = (item for item in items if item['role'] == 'option' and
               item['label'] == 'CONSTRUCT SENSOR ARRAY (4 TURNS)')
    if not cursor['enabled']:
        raise VisionError('Original Sensor Array row is not visibly available')
    return items, {'sensor_control': cursor['id']}


def tile_state(world, xy):
    grid = world['world_tiles']
    tile, = (entry for entry in grid['tiles'] if entry[1:3] == xy)
    return {'tile_xy': tile[1:3], 'native_row': tile, 'native_columns': grid['tile_columns'],
            'territory_owner_slot': tile[7], 'occupant_slot': tile[8], 'items': tile[9]}


def former_actor(native):
    candidates = [actor for actor in native['units'] if (actor['owner'], actor['prototype_id']) == (1, DESIGN)]
    if len(candidates) > 1:
        raise ProtocolError('Original field trace has multiple owner1 and design67 actors')
    return candidates[0] if candidates else None


def relay_state(vision, label, modal, painter, capture_map=False):
    frame = vision.path / f'{label}.png'
    deadline, error = time.monotonic() + 22, None
    time.sleep(.65)
    while time.monotonic() < deadline:
        vision.driver.snapshot(frame)
        try:
            raw = original.native(vision.driver)
            world = organic.accepted.source.support.original_world(vision.driver, vision.controller, raw)
            if (world['all_faction_diplomacy']['modal'] != modal or
                    raw['turn'] != NATIVE_TURN + int(label == 'cityless-next-turn')):
                raise VisionError('Original Thorny Vineyard field context has not settled')
            image = replay.screenshot(frame, vision)
            if list(image.size) != SIZE:
                raise ProtocolError('Original Thorny Vineyard field case needs a physical 1024 by 768 viewport')
            elements, details = painter(image)
            return field_point(vision, label, world, elements, capture_map, **details)
        except (VisionError, ValueError) as fault:
            error = fault
            time.sleep(.25)
    raise ProtocolError(f'Original Thorny Vineyard field checkpoint {label} did not settle: {error}')


def field_point(vision, label, world, elements, camera=False, **details):
    native = world['native']
    point = funded.snapshot_state(vision, label, world, elements, camera, former=former_actor(native),
                                  work_tile=tile_state(world, TARGET), home_tile=tile_state(world, SITE), **details)
    return point


def preserve_birth(vision, birth):
    receipt = read_json(vision.path / 'born.private.json')['state']
    if prior.traced_world(receipt) != birth['world']:
        raise ProtocolError('Original field trace birth receipt differs from the funded observation')
    return field_point(vision, 'field-birth', receipt, birth['locations']['elements'], True)


def route(driver, vision, birth):
    first = preserve_birth(vision, birth)
    first['id'] = 'born'
    first['input_key'] = 'KP_Left'
    original.base.raw_key(driver, 'KP_Left')
    moved = relay_state(vision, 'moved-west', 0, lambda frame: map_view(frame, vision, 'moved-west'), True)
    actor = moved['former']
    if not actor or ([actor['x'], actor['y']], actor['movement_spent']) != (TARGET, 3):
        raise ProtocolError('Original Rover Formers did not reach the guarded west tile')
    city.click(driver, moved, 'menu', (60, 539))
    reader = rover.menus.glyphs.IngameMenuVision()
    try:
        menu = relay_state(vision, 'game-menu', 0, lambda frame: gameplay_menu(frame, reader, False))
        city.click(driver, menu, 'terraform', (27, 445))
        terrain = relay_state(vision, 'terraform-menu', 1, lambda frame: gameplay_menu(frame, reader, True))
    finally:
        reader.close()
    city.click(driver, terrain, terrain['sensor_control'], (315, 171))
    issued = relay_state(vision, 'sensor-issued', 0, lambda frame: map_view(frame, vision, 'sensor-issued'), True)
    actor = issued['former']
    if not actor or (actor['order_code'], actor['work'], actor['movement_spent']) != (ORDER, 2, 6):
        raise ProtocolError('Original Sensor Array order was not assigned to the guarded Rover Formers')
    issued['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    vision.pending_year = 2745
    _, acknowledgments = replay.advance(driver, vision, vision.path, vision.controller, 2745)
    if acknowledgments:
        raise ProtocolError('Original Sensor Array follow-through has an unverified acknowledgment')
    last = relay_state(vision, 'cityless-next-turn', 0, lambda frame: map_view(frame, vision, 'cityless-next-turn'), True)
    return [first, moved, menu, terrain, issued, last]


def primary_comparison(previous):
    comparison = []
    for year in (2744, 2745):
        row = previous[f'my{year}.private.json']
        world = row['state']
        stack = organic.gaian_stack(world['native'])
        sites = [queue for queue in world['queues'] if queue['owner'] == 1]
        if (row['year'], world['native']['turn']) != (year, year - 2100):
            raise ProtocolError('Original primary Thorny Vineyard comparison has the wrong timeline')
        comparison.append({'year': year, 'native_turn': world['native']['turn'], 'gaian_cities': sites,
                           'gaian_units': stack, 'home_tile': tile_state(world, SITE), 'work_tile': tile_state(world, TARGET)})
    before, after = comparison
    if (len(before['gaian_cities']) != 1 or before['gaian_cities'][0] != {
            'base_slot': 45, 'owner': 1, 'tile': SITE, 'project': 65, 'waiting': [], 'minerals': 4} or
            after['gaian_cities'] or Counter(row['prototype_id'] for row in after['gaian_units']) != DESIGNS or
            not all([row['x'], row['y']] == PRIMARY_DESTINATION for row in after['gaian_units'])):
        raise ProtocolError('Original uninterrupted late city-loss witness differs from the sealed branch')
    return comparison


def verify(trace, previous):
    if tuple(point['id'] for point in trace) != PHASES:
        raise ProtocolError('Original field trace has a different checkpoint sequence')
    basic = [(SITE, 0, 0, 0, 0, 0x20109400), (TARGET, 0, 0, 3, 0, 0x20109402),
             (TARGET, 0, 0, 3, 0, 0x20109402), (TARGET, 0, 0, 3, 1, 0x20109402),
             (TARGET, ORDER, 2, 6, 0, 0x20109402)]
    for point, expected in zip(trace[:-1], basic, strict=True):
        actor = point['former']
        if (actor is None or (actor['runtime_id'], actor['owner'], actor['prototype_id'],
                              actor['home_base_id'], actor['damage']) != (148, 1, DESIGN, 45, 0) or
                ([actor['x'], actor['y']], actor['order_code'], actor['work'], actor['movement_spent'],
                 point['modal'], point['work_tile']['items']) != expected or
                point['work_tile']['territory_owner_slot'] != 1 or point['city'] != trace[0]['city']):
            raise ProtocolError(f'Original Rover Formers or field state differs at {point["id"]}')
        world, baseline = point['world'], trace[0]['world']
        if any(world['native'][key] != baseline['native'][key] for key in ('players', 'bases', 'turn')):
            raise ProtocolError('Original field inputs changed an unscoped faction or city')
        if ([row for row in world['native']['units'] if row['runtime_id'] != 148] !=
                [row for row in baseline['native']['units'] if row['runtime_id'] != 148] or
                any(world[key] != baseline[key] for key in ('prototypes', 'queues')) or
                point['all_faction_energy'] != trace[0]['all_faction_energy']):
            raise ProtocolError('Original terrain input altered the other actors, designs or production')
    before, after = trace[-2:]
    if (after['city'] is not None or after['former'] is not None or after['work_tile']['items'] != 0x20108400 or
            after['home_tile']['items'] != 0x20108402 or
            [after[key]['territory_owner_slot'] for key in ('home_tile', 'work_tile')] != [-1, -1] or
            any(point['work_tile']['items'] & SENSOR for point in trace) or
            any(point['existing_design'] != trace[0]['existing_design'] for point in trace)):
        raise ProtocolError('Original city-loss and order-loss follow-through differs')
    stack = after['gaian_units']
    if (after['selection'] != {'mode': 1, 'selected_native_slot': 136} or
            [unit['runtime_id'] for unit in stack] != SLOTS or Counter(unit['prototype_id'] for unit in stack) != DESIGNS or
            not all(([unit['x'], unit['y']], unit['home_base_id'], unit['order_code']) == (FRESH_DESTINATION, -1, 0)
                    for unit in stack) or
            next(unit['prototype_id'] for unit in stack if unit['runtime_id'] == 136) != 0):
        raise ProtocolError('Original subsequent Gaian cityless stack differs')
    reference = primary_comparison(previous)
    return {'former_at_issuance': before['former'], 'former_observed_next_turn': after['former'],
            'sensor_observed_on_work_tile': False, 'retained_design': after['existing_design'],
            'absent_city_site': SITE, 'work_tile': TARGET, 'new_stack_tile': FRESH_DESTINATION,
            'primary_comparison': reference}


def capture(args, spec, directory):
    paid_spec, paid_source, fixture, organic_record, originals, previous = sources(args.inputs, spec)
    save, session, primary, primary_found, direct_city = originals
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Thorny Vineyard field replay')
    with ExitStack() as cleanup:
        menu = original.base.FactionVision()
        cleanup.callback(menu.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Thorny Vineyard field runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Thorny Vineyard field replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Thorny Vineyard field replay has an unrelated slot in its selector')
        copied = saves / organic.SAVE
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, spec['save_sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Thorny Vineyard field initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        vision = funded.FundedVision(directory, driver, saves, direct_city)
        cleanup.callback(vision.vision.close)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = organic.load(driver, vision, directory)
        initial = organic.accepted.source.support.original_world(driver, vision.controller, raw)
        compared = {'reloaded': organic.cityless.loaded_comparison(initial, primary)}
        quote = funded.observed_funded_prefix(driver, vision, organic_record)
        found = read_json(directory / 'founded-notice.private.json')['state']
        compared['founded'] = organic.cityless.loaded_comparison(found, primary_found)
        if loaded != organic_record['load'] or compared != organic_record['source_comparison']:
            raise ProtocolError('Original field trace matched a different starting Load or founding')
        paid_trace, paid_outcome = funded.paid_route(driver, vision, quote)
        if paid_trace != paid_source['trace'] or paid_outcome != paid_source['outcome']:
            raise ProtocolError('Original field trace did not reproduce the exact live funded birth')
        trace = route(driver, vision, paid_trace[-1])
        for path in (save, copied):
            replay.private_source(path, spec['save_sha256'])
        output = {'verified_funded_prefix': {'phases': [point['id'] for point in paid_trace],
                                                'archive_sha256': spec['funded_archive_sha256'],
                                                'source_save_sha256': paid_spec['save_sha256']},
                  'trace': trace, 'outcome': verify(trace, previous)}
        metadata = dict(driver.metadata, source_save_sha256=spec['save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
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
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Thorny Vineyard field request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Thorny Vineyard field replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Thorny Vineyard field adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Thorny Vineyard Sensor Array replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
