#!/usr/bin/env python3
"""Observe an original Fusion Laser Needlejet's first local sortie and home refueling."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t700_needlejet_production_original as production
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t700-needlejet-sortie.json'
DOCUMENT = HERE / 'workshop-t700-needlejet-sortie-contract.md'
PRODUCTION_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t700-needlejet-production.json'
original, prior, replay, campaign, paint = production.original, production.prior, production.replay, production.campaign, production.paint
paid, free, city, glyph, probe = production.paid, production.free, production.city, production.glyph, production.probe
OAK, EAST, CITY, DESIGN = production.OAK, [6, 38], production.CITY, production.DESIGN
SIZE = [1024, 768]
BORN, REFUELED = production.BORN, 101


def fingerprint():
    digest = sha256(production.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, PRODUCTION_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(production.CASES)
    case, = suite['cases']
    if (spec['production_case'], spec['production_archive_sha256'], spec['save_sha256'], spec['flying_design'],
            spec['home_base_slot'], spec['home_tile'], spec['east_tile'], spec['starting_native_turn'],
            spec['ending_native_turn']) != (case['id'], campaign.digest(PRODUCTION_ARCHIVE), case['input']['save_sha256'],
                                            DESIGN, CITY, OAK, EAST, 707, 708):
        raise ProtocolError('Original Needlejet sortie differs from its declared production route')
    archived = read_json(PRODUCTION_ARCHIVE)
    if archived['repeat'] != 2:
        raise ProtocolError('Original Needlejet sortie requires the sealed exact production route')
    actual = validate_observations(archived, suite)[case['id']]
    return actual, production.sources(folder, case['input'])


def aircraft_hud(image, vision, year, remaining, fuel, map_clear):
    items, _ = probe.map_paint(image, vision, year)
    for identity, area, color, label, alias in (
            ('unit-name', (12, 640, 123, 653), probe.UNIT_INK, 'LASER NEEDLEJET', 'LASER NEEXILEJET'),
            ('unit-stats', (12, 653, 123, 668), probe.UNIT_INK, '(2-1-12*2)', None),
            ('unit-home', (12, 680, 165, 694), probe.UNIT_INK, 'RESPLENDENT OAK', None),
            ('unit-moves', (12, 695, 160, 709), probe.UNIT_INK, f'MOVES: {remaining}', None),
            ('unit-fuel-caption', (12, 709, 41, 723), probe.UNIT_INK, 'FUEL:', None),
            ('unit-fuel', (41, 709, 81, 723), (0, 255, 0), f'{fuel}/24', f'{fuel}124'),
            ('unit-orders', (12, 723, 153, 739), probe.UNIT_INK, 'NO ORDERS', None)):
        items.append(glyph(image, vision, identity, area, color, label, alternate=alias))
    if map_clear:
        items.extend((glyph(image, vision, 'city-map-name', (480, 328, 579, 342), (16, 228, 0), 'RESPLENDENT OAK'),
                      glyph(image, vision, 'city-map-project', (480, 343, 579, 357), (16, 228, 0), '(LASER NEEDLEJET)')))
    return items


def turn_confirmation(image, vision, selection):
    items = [glyph(image, vision, 'title', (405, 260, 619, 281), paint.BLUE, 'OPERATIONS DIRECTOR'),
             glyph(image, vision, 'message-1', (269, 289, 754, 309), paint.BLUE,
                   'SOME OF OUR UNITS HAVE NOT YET MOVED THIS TURN. DO YOU REALLY WANT TO'),
             glyph(image, vision, 'message-2', (269, 309, 754, 330), paint.BLUE, 'END THE TURN NOW?')]
    for identity, label, top in (('cancel', 'CANCEL.', 340), ('yes', 'YES, END THE TURN.', 362)):
        selected = image.getpixel((700, top + 10)) in city.locator.SELECTED
        if selected != (identity == selection):
            raise VisionError('Original end-turn choice focus has not settled')
        items.extend((paint.element(identity, 'option', label,
                                    paint.bounds(image, (270, top - 2, 751, top + 21), paint.spatial.CONTROL_FILL),
                                    'painted-control', selected=selected),
                      glyph(image, vision, identity + '-label', (273, top + 3, 430, top + 19), paint.BLACK, label, identity)))
    items.extend(city.control(image, vision, 'ok', 'OK', (270, 389, 751, 414), (490, 394, 532, 410)))
    return items


def projection(tile, camera, width):
    left, top = camera['top_left_tile_xy']
    x, y = camera['pixel_origin_xy']
    dx, dy = camera['pixels_per_half_tile_xy']
    if (camera['zoom_factor'], camera['pixels_per_tile_xy'], (dx, dy), width) != (0, [96, 48], (48, 24), 40):
        raise ProtocolError('Original Needlejet sortie requires the measured wrap and viewport scale')
    result = [x + ((tile[0] - left) % width) * dx, y + (tile[1] - top) * dy]
    if not all(0 <= value < size for value, size in zip(result, SIZE, strict=True)):
        raise ProtocolError('Original Needlejet projection is outside the physical viewport')
    return result


def measure(driver, vision, phase, turn, tile, spent, moves, fuel, prompt=None):
    def painter(image):
        items = aircraft_hud(image, vision, turn + 2100, moves, fuel, prompt is None)
        if prompt is not None:
            items.extend(turn_confirmation(image, vision, prompt))
        return items

    row = vision.observe(driver, phase, painter, turn=turn, modal=int(prompt is not None))
    raw = read_json(vision.directory / f'{phase}.private.json')['state']
    slot = BORN if turn == 707 else REFUELED
    unit, = row['aircraft']
    if (row['world']['selection'], unit) != ({'mode': 1, 'selected_native_slot': slot}, {
            'runtime_id': slot, 'owner': 1, 'prototype_id': DESIGN, 'prototype_name': 'Laser Needlejet',
            'x': tile[0], 'y': tile[1], 'home_base_id': CITY, 'movement_spent': spent, 'damage': 0,
            'order_code': 0, 'work': 0}):
        raise ProtocolError(f'Original Needlejet identity, selection, movement or home differ at {phase}')
    native = row['world']['native']
    camera = free.source.rover.map_camera.camera(driver)
    points = [projection(target, camera, native['map']['width']) for target in (OAK, EAST)]
    if points != [[528, 312], [624, 312]]:
        raise ProtocolError('Original Needlejet camera changed from its measured city and east tile projection')
    table = raw['world_tiles']
    rows = [dict(zip(table['tile_columns'], line, strict=True)) for line in table['tiles'] if line[1:3] in (OAK, EAST)]
    if [([value['x'], value['y']], value['territory_owner_slot']) for value in rows] != [(OAK, 1), (EAST, 1)]:
        raise ProtocolError('Original Needlejet sortie left its measured two friendly tiles')
    row.update(camera=camera, oak_viewport_point=points[0], east_viewport_point=points[1], local_tiles=rows,
               hud_values={'moves': moves, 'fuel': [fuel, 24], 'fuel_color_rgb': [0, 255, 0]})
    return row


def fly(driver, vision):
    start = len(vision.trace)
    point = measure(driver, vision, 'sortie-born', 707, OAK, 0, 12, 24)
    if any([actor['x'], actor['y']] == EAST for actor in point['world']['native']['units'] + point['world']['native']['bases']):
        raise ProtocolError('Original sortie east tile contains an actor or city')
    original.base.raw_key(driver, 'KP_Right')
    point['input'] = {'control': 'keypad-east', 'key': 'KP_Right'}
    point = measure(driver, vision, 'one-east', 707, EAST, 3, 11, 23)
    original.base.raw_key(driver, 'KP_Left')
    point['input'] = {'control': 'keypad-west', 'key': 'KP_Left'}
    point = measure(driver, vision, 'returned-oak', 707, OAK, 6, 10, 22)
    city.click(driver, point, 'turn-complete', (890, 584))
    point = measure(driver, vision, 'turn-cancel-focused', 707, OAK, 6, 10, 22, 'cancel')
    city.click(driver, point, 'yes', (400, 373))
    point = measure(driver, vision, 'turn-yes-focused', 707, OAK, 6, 10, 22, 'yes')
    city.click(driver, point, 'ok', (511, 402))
    measure(driver, vision, 'home-refueled', 708, OAK, 0, 12, 24)
    return vision.trace[start:]


def verify(trace, birth):
    start, east, west, notice, focus, end = trace
    if any(start[key] != birth[key] for key in ('world', 'native_design_registry', 'cities', 'all_faction_energy', 'aircraft')):
        raise ProtocolError('Original sortie did not begin at the exact frozen birth')
    base_world = start['world']
    for row in (east, west, notice, focus):
        world = row['world']
        aircraft, = row['aircraft']
        actors = [aircraft if unit['runtime_id'] == BORN else unit for unit in base_world['native']['units']]
        if (world['native'] != {**base_world['native'], 'units': actors} or world['queues'] != base_world['queues'] or
                world['diplomacy'] != {**base_world['diplomacy'], 'modal': row['modal']} or
                row['native_design_registry'] != start['native_design_registry'] or
                row['all_faction_energy'] != start['all_faction_energy']):
            raise ProtocolError(f'Original sortie changed an unrelated actor, queue or faction at {row["id"]}')
    if any(notice[key] != focus[key] for key in ('world', 'local_tiles', 'aircraft', 'hud_values')):
        raise ProtocolError('Original Yes focus changed native state before confirmation')
    if tuple([tile['occupant_slot'] for tile in row['local_tiles']] for row in trace) != (
            [1, 7], [1, 1], [1, 1], [1, 1], [1, 1], [1, 1]):
        raise ProtocolError('Original raw east tile occupancy field differs after departure or round settlement')
    if not any((unit['owner'], unit['x'], unit['y']) == (1, *EAST) for unit in east['aircraft']) or any(
            [unit['x'], unit['y']] == EAST for row in (west, end) for unit in row['world']['native']['units']):
        raise ProtocolError('Original living aircraft placement differs from the native tile samples')
    if (end['cities']['oak'] != {**start['cities']['oak'], 'minerals': 1} or end['cities']['children'] != start['cities']['children'] or
            end['all_faction_energy'] != {**start['all_faction_energy'], 'player:1': 203, 'player:2': 263}):
        raise ProtocolError('Original refueling boundary did not preserve the measured city and reserve outcomes')
    prefix_group = Counter(tuple(sorted((key, value) for key, value in unit.items() if key != 'runtime_id'))
                           for unit in start['standing_speeders'])
    for row in trace:
        if Counter(tuple(sorted((key, value) for key, value in unit.items() if key != 'runtime_id'))
                   for unit in row['standing_speeders']) != prefix_group:
            raise ProtocolError('Original sortie changed the standing Gaian Speeder group')
    changes = free.registry_changes(start['native_design_registry'], end['native_design_registry'])
    registry = {row['slot']: row for row in end['native_design_registry']}
    hive_start, hive_end = (row['world']['native']['players'][1] for row in (start, end))
    hive_new = sorted(set(hive_end['owned_tech_ids']) - set(hive_start['owned_tech_ids']))
    mound, = [row for row in end['world']['queues'] if row['owner'] == 2 and row['tile'] == [23, 5]]
    if (hive_new != [21] or registry[164]['name'] != 'Grav Quantum Artillery' or
            (mound['base_slot'], mound['project'], mound['minerals']) != (23, 164, 51) or
            any((unit['owner'], unit['prototype_id']) == (2, 164) for unit in end['world']['native']['units']) or
            registry[DESIGN] != next(row for row in start['native_design_registry'] if row['slot'] == DESIGN)):
        raise ProtocolError('Original sortie settled to a different tracked rival design or technology readback')
    return {'outbound_aircraft': east['aircraft'][0], 'returned_aircraft': west['aircraft'][0],
            'refueled_aircraft': end['aircraft'][0], 'oak_after_turn': end['cities']['oak'],
            'rival_technology_acquired': hive_new, 'rival_mound_project': mound,
            'registry_changes_during_turn': changes}


def capture(args, spec, directory):
    frozen, (reference, refusal, originals) = sources(args.inputs, spec)
    save, session, primary_worlds, _ = originals
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Needlejet sortie')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), production.ProductionVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Needlejet sortie runtime differs from its sealed source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Needlejet sortie requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original sortie has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, spec['save_sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2801)
        controller = campaign.Campaign(driver, vision, directory, saves)
        vision.controller = controller
        actual = free.source.accepted.source.support.original_world(driver, controller, raw)
        compared = free.source.cityless.loaded_comparison(actual, primary_worlds[2801])
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != refusal['load'] or compared != reference['verified_opening']['source_comparison']:
            raise ProtocolError('Original Needlejet sortie did not reproduce the exact Load')
        opening = paid.opening_trace(driver, vision, directory, controller, refusal['trace'])
        paid_prefix = paid.field_route(driver, vision, directory, controller, opening)
        refit = paid.verify_result(paid_prefix, refusal['uninterrupted']['trace'][-1])
        if paid_prefix != reference['trace'] or refit != reference['outcome']:
            raise ProtocolError('Original Needlejet sortie did not reproduce the complete paid route')
        built = production.route(driver, vision, controller)
        construction = production.verify_trace(built, paid_prefix[-1])
        if built != frozen['trace'] or construction != frozen['outcome']:
            raise ProtocolError('Original Needlejet sortie did not reproduce the complete construction route')
        phases = [point['id'] for point in built]
        birth = built[-1]
        trace = fly(driver, vision)
        outcome = verify(trace, birth)
        for path in (save, copied):
            replay.private_source(path, spec['save_sha256'])
        result = {'verified_production_prefix': {'phases': phases, 'archive_sha256': spec['production_archive_sha256']},
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=spec['save_sha256'], map_sha256=session['map_sha256'],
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
        raise ProtocolError('Undeclared original TRACE700 Needlejet sortie case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE700 sortie needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE700 Needlejet sortie adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE700 Needlejet sortie failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
