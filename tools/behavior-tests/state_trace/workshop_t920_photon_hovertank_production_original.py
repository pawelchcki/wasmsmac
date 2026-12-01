#!/usr/bin/env python3
"""Observe an original TRACE920 Photon Evasive birth and initial move."""

import argparse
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
from state_trace import workshop_t920_photon_hovertank_original as hover
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t920-photon-hovertank-production.json'
DOCUMENT = HERE / 'workshop-t920-photon-hovertank-production-contract.md'
DESIGN_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t920-photon-hovertank.json'
original, prior, replay, campaign, paint = hover.original, hover.prior, hover.replay, hover.campaign, hover.paint
city, glyph, earlier = hover.city, hover.glyph, hover.former.earlier
TURN, END_TURN, DESIGN, BORN, FRIEND = hover.TURN, hover.TURN + 1, hover.NEW, 302, 34
SIZE = hover.SIZE
HOME, EAST = [4, 38], [6, 38]
NAME = hover.NEW_NAME
FRIEND_ACTOR = {'runtime_id': FRIEND, 'owner': 1, 'x': 6, 'y': 38, 'prototype_id': 64, 'prototype_name': 'Recon Speeder',
                'damage': 0, 'order_code': 2, 'movement_spent': 0, 'work': 0, 'home_base_id': 40}


def fingerprint():
    digest = sha256(hover.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DESIGN_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    design_suite = read_json(hover.CASES)
    design_case, = design_suite['cases']
    if (spec['design_case'], spec['design_archive_sha256'], spec['save_sha256'], spec['start_native_turn'],
            spec['end_native_turn'], spec['city_slot'], spec['city_tile'], spec['design_slot'], spec['move_target_tile']) != (
            design_case['id'], campaign.digest(DESIGN_ARCHIVE), design_case['input']['save']['sha256'], TURN,
            END_TURN, hover.OAK, HOME, DESIGN, EAST):
        raise ProtocolError('Original TRACE920 production does not match the repeated Workshop source')
    archived = read_json(DESIGN_ARCHIVE)
    source = validate_observations(archived, design_suite)[design_case['id']]
    if archived['repeat'] != 2:
        raise ProtocolError('Original TRACE920 production requires two original Workshop source repeats')
    save, session, primary, _ = hover.sources(folder, design_case['input'])
    return save, session, primary, source


def queue_view(image, vision):
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK'),
             glyph(image, vision, 'project-name', (10, 639, 136, 654), (53, 61, 115), NAME.upper()),
             glyph(image, vision, 'project-turns', (27, 726, 122, 741), (68, 100, 160), 'TURNS: 0', alternate='TURNS: O'),
             glyph(image, vision, 'mineral-intake', (448, 350, 527, 367), (144, 184, 228), '002-001',
                   alternate='002 - 001'),
             glyph(image, vision, 'mineral-surplus', (722, 351, 757, 367), (176, 212, 235), '+001')]
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {'painted_project_turns': 0}


def notice(image, vision, kind):
    items = [glyph(image, vision, 'notice-title', (398, 260, 626, 282), paint.BLUE, 'OPERATIONS DIRECTOR')]
    lines = ('U.N. HEADQUARTERS (HIVE) BUILDS SKY HYDROPONICS LAB.',) if kind == 'hive-satellite' else (
        'SUNSPOT ACTIVITY HAS DISRUPTED OUR COMMUNICATIONS! OUR',
        'DIPLOMATIC COMMLINKS MAY BE DISABLED FOR UP TO 20 TURNS! SPY',
        'REPORTS FROM ENEMY FACTIONS MAY ALSO BE SPOTTY.',
    )
    for index, line in enumerate(lines):
        top = 291 + index * 20
        items.append(glyph(image, vision, f'notice-line-{index}', (384, top, 828, top + 19), paint.BLUE, line))
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (489, 423, 534, 440)))
    return items, {'notice': kind}


def map_view(image, vision, phase):
    items, _ = earlier.probe.map_paint(image, vision, 2100 + (TURN if phase == 'pending-turn' else END_TURN))
    green, hud = (16, 228, 0), earlier.probe.UNIT_INK
    items.append(glyph(image, vision, 'map-capital', (278, 327, 398, 343), green, 'CHILDREN OF EARTH'))
    for identity, label, area in (('map-oak', 'RESPLENDENT OAK', (469, 327, 589, 343)),
                                  ('map-oak-project', '(PHOTON EVASIVE)', (476, 343, 581, 356))):
        if phase == 'birth-settled':
            items.append(paint.element(identity, 'text', label, paint.bounds(image, area, {green}),
                                       'native-text-and-glyphs'))
        else:
            items.append(glyph(image, vision, identity, area, green, label,
                               alternate='RESPLENUENT OAK' if identity == 'map-oak' else None))
    if phase != 'pending-turn':
        items.append(glyph(image, vision, 'unit-name', (12, 634, 143, 653), hud, NAME.upper()))
    if phase == 'first-east-move':
        for identity, area, label in (
                ('unit-stats', (12, 653, 144, 667), '(2-5-3*2)'),
                ('unit-morale', (12, 667, 144, 681), 'GREEN'),
                ('unit-home', (12, 681, 144, 695), 'RESPLENDENT OAK'),
                ('unit-moves', (12, 695, 144, 709), 'MOVES: 2'),
                ('unit-orders', (12, 709, 144, 723), 'NO ORDERS')):
            items.append(glyph(image, vision, identity, area, hud, label))
    return items, {}


def actors(world, prototype):
    return [row for row in world['native']['units'] if row['prototype_id'] == prototype]


def observe(driver, vision, phase, turn, modal, painter):
    frame = vision.directory / f'{phase}.png'
    previous, error = None, None
    deadline = time.monotonic() + 35
    time.sleep(.65)
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            live = original.native(driver)
            state = hover.free.source.accepted.source.support.original_world(driver, vision.controller, live)
            if (live['turn'], state['all_faction_diplomacy']['modal']) != (turn, modal):
                raise VisionError('Original TRACE920 year or modal has not settled')
            image = replay.screenshot(frame, vision)
            if list(image.size) != SIZE:
                raise ProtocolError('Original TRACE920 requires its physical viewport')
            items, extras = painter(image)
            capital, oak = [row for row in state['queues'] if row['owner'] == 1]
            world = prior.traced_world(state)
            point = {'id': phase, 'native_turn': turn, 'modal': modal, 'capital': capital, 'oak': oak,
                     'all_faction_energy': city.energy.balances(driver), 'native_design_registry': state['prototype_registry'],
                     'viewport_size': SIZE, 'locations': prior.location_set(items), 'world': world, **extras}
            if phase in ('pending-turn', 'birth-settled', 'first-east-move'):
                camera = point['camera'] = hover.free.source.rover.map_camera.camera(driver)
                project = hover.baseline.prior_case.flight.projection
                point['oak_viewport_point'] = project(HOME, camera, live['map']['width'])
                point['stack_destination_viewport_point'] = project(EAST, camera, live['map']['width'])
                if phase != 'pending-turn':
                    unit, = actors(world, DESIGN)
                    point['actor_viewport_point'] = project([unit['x'], unit['y']], camera, live['map']['width'])
            if point == previous:
                campaign.write_json(vision.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                return point
            previous = point
        except (VisionError, ValueError) as fault:
            error = str(fault)
            previous = None
        time.sleep(.3)
    raise ProtocolError(f'Original TRACE920 {phase} did not settle: {error}')


def run_production(driver, vision, reference):
    prefix = list(hover.route(driver, vision))
    if prefix != reference['trace']:
        raise ProtocolError('Original TRACE920 production did not repeat the measured Workshop and Cancel prefix')
    start = {**prefix[-1], 'id': 'authoring-map-return', 'input': {'control': 'base-locator', 'key': 'ctrl+b'}}
    original.base.raw_key(driver, 'ctrl+b')
    locator = vision.observe(driver, 'build-locator',
                             lambda image: (earlier.locator_view(image, vision, 'oak'), {}), 1)
    city.click(driver, locator, 'zoom', (567, 354))
    base = vision.observe(driver, 'build-oak-city', lambda image: hover.city_view(image, vision))
    city.click(driver, base, 'change', (187, 724))
    opened = vision.observe(driver, 'build-picker', lambda image: hover.catalogue(image, vision, hover.native_options(driver), 15), 1)
    city.click(driver, opened, 'option-3', (632, 120))
    focused = vision.observe(driver, 'build-photon-focused',
                             lambda image: hover.catalogue(image, vision, hover.native_options(driver), 3), 1)
    city.click(driver, focused, 'ok', (561, 515))
    queued = vision.observe(driver, 'photon-queued', lambda image: queue_view(image, vision))
    city.click(driver, queued, 'close-city', (648, 524))
    pending = observe(driver, vision, 'pending-turn', TURN, 0, lambda image: map_view(image, vision, 'pending-turn'))
    city.click(driver, pending, 'turn-complete', (890, 584))
    satellite = observe(driver, vision, 'hive-satellite-notice', TURN, 1,
                        lambda image: notice(image, vision, 'hive-satellite'))
    city.click(driver, satellite, 'ok', (511, 432))
    sunspot = observe(driver, vision, 'sunspot-disruption-notice', END_TURN, 1,
                       lambda image: notice(image, vision, 'sunspot-disruption'))
    city.click(driver, sunspot, 'ok', (511, 432))
    birth = observe(driver, vision, 'birth-settled', END_TURN, 0, lambda image: map_view(image, vision, 'birth-settled'))
    vehicle, = actors(birth['world'], DESIGN)
    east_stack = [row for row in birth['world']['native']['units'] if [row['x'], row['y']] == EAST]
    if (birth['world']['selection'], [vehicle['x'], vehicle['y']], east_stack) != (
            {'mode': 1, 'selected_native_slot': BORN}, HOME, [FRIEND_ACTOR]):
        raise ProtocolError('Original TRACE920 newly selected actor or friendly east tile differs before movement')
    original.base.raw_key(driver, 'KP_Right')
    birth['input'] = {'control': 'move-east', 'key': 'KP_Right'}
    arrival = observe(driver, vision, 'first-east-move', END_TURN, 0, lambda image: map_view(image, vision, 'first-east-move'))
    return [start, locator, base, opened, focused, queued, pending, satellite, sunspot, birth, arrival], [row['id'] for row in prefix]


def verify(trace, reference):
    start, locator, base, opened, focus, queued, pending, satellite, sunspot, born, moved = trace
    origin = start['oak']
    committed = {**origin, 'project': DESIGN}
    finished = {**committed, 'minerals': 1}
    if ([row['oak'] for row in trace] != [origin] * 5 + [committed] * 4 + [finished] * 2 or
            (origin['base_slot'], origin['tile'], origin['project'], origin['minerals'])
            != (hover.OAK, HOME, -11, 42) or any(row['capital'] != start['capital'] for row in trace)):
        raise ProtocolError('Original TRACE920 Oak, capital, or queue changed outside the measured production')
    focused = reference['trace'][13]['production_picker']
    if (opened['production_picker'], focus['production_picker']) != ({**focused, 'selected': 15}, focused):
        raise ProtocolError('Original TRACE920 re-opened production catalogue differs')
    # The click changes only Oak's active project before the ordinary turn.
    raw = focus['world']
    native = raw['native']
    expected = {**raw, 'native': {**native, 'bases': [{**row, 'project_id': DESIGN} if row['runtime_id'] == hover.OAK else row
                                                    for row in native['bases']]},
                'queues': [committed if row['base_slot'] == hover.OAK else row for row in raw['queues']],
                'diplomacy': {**raw['diplomacy'], 'modal': 0}}
    if (queued['world'] != expected or pending['world'] != expected or
            any(row['all_faction_energy'] != start['all_faction_energy'] for row in trace[:7])):
        raise ProtocolError('Original TRACE920 queue confirmation changes more than the active project')
    if ((satellite['native_turn'], satellite['modal'], satellite['notice'], sunspot['native_turn'], sunspot['modal'],
         sunspot['notice']) != (TURN, 1, 'hive-satellite', END_TURN, 1, 'sunspot-disruption') or
            [(row['all_faction_energy']['player:1'], row['all_faction_energy']['player:2'])
             for row in trace[7:]] != [(614, 72), (614, 110), (615, 110), (615, 110)]):
        raise ProtocolError('Original TRACE920 ambient notices or treasury checkpoints differ')
    initial = reference['outcome']['applied_design']
    final = {**initial, 'flags': 5, 'prototyped': True}
    before_roster = start['native_design_registry']
    after_roster = [final if row['slot'] == DESIGN else row for row in before_roster]
    if ([row['native_design_registry'] for row in trace] != [before_roster] * 9 + [after_roster] * 2 or
            any(actors(row['world'], DESIGN) for row in trace[:-2])):
        raise ProtocolError('Original TRACE920 Photon prototype changes at the wrong stage')
    before_move = {'runtime_id': BORN, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': DESIGN, 'prototype_name': NAME,
                   'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': hover.OAK}
    after_move = {**before_move, 'x': EAST[0], 'movement_spent': 3}
    if ([actors(row['world'], DESIGN) for row in (born, moved)] != [[before_move], [after_move]] or
            any(actors(row['world'], hover.OLD) != [hover.RECON_ACTOR] for row in trace) or
            any(row['world']['selection'] != {'mode': 1, 'selected_native_slot': BORN} for row in (born, moved))):
        raise ProtocolError('Original TRACE920 prototype actor or existing Recon Tank differs')
    native = born['world']['native']
    motion = moved['world']
    expect_units = [after_move if row['runtime_id'] == BORN else row for row in native['units']]
    locations = born['world']['entity_locations']
    expect_locations = [{**row, 'tile': EAST, 'tile_visibility_mask': 255} if row['native_slot'] == BORN else row
                        for row in locations['units']]
    expect_motion = {**born['world'], 'native': {**native, 'units': expect_units},
                     'entity_locations': {**locations, 'units': expect_locations},
                     'entity_locations_sha256': motion['entity_locations_sha256']}
    stack = [row for row in motion['native']['units'] if [row['x'], row['y']] == EAST]
    if motion != expect_motion or stack != [FRIEND_ACTOR, after_move]:
        raise ProtocolError('Original TRACE920 first east move affected a different actor or world scope')
    return {'oak_before_turn': committed, 'oak_after_birth': finished, 'newborn': before_move, 'after_first_east': after_move,
            'friendly_stacked_actor': FRIEND_ACTOR, 'existing_recon_tank': hover.RECON_ACTOR,
            'design_after_birth': final, 'ordinary_turns': 1}


def capture(args, spec, directory):
    save, session, primary, reference = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE920 production replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), hover.PhotonTankVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE920 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE920 production requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE920 has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        expected = spec['save_sha256']
        replay.private_source(copied, expected)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE920 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2100 + TURN)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != reference['load']:
            raise ProtocolError('Original TRACE920 Load differs from its repeated Workshop source')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        vision.primary = primary
        trace, prefix = run_production(driver, vision, reference)
        outcome = verify(trace, reference)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'replayed_workshop_checkpoints': prefix, 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original TRACE920 Photon Hovertank production case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE920 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE920 Photon Hovertank production adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE920 Photon Hovertank production failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
