#!/usr/bin/env python3
"""Observe an actual original TRACE910 Enhanced Fusion Speeder Probe Team prototype birth."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t910_algorithmic_probe_original as armor
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t910-algorithmic-funded-production.json'
DOCUMENT = HERE / 'workshop-t910-algorithmic-funded-production-contract.md'
DESIGN_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t910-algorithmic-probe.json'
original, prior, replay, campaign, paint = armor.original, armor.prior, armor.replay, armor.campaign, armor.paint
city, glyph, earlier = armor.city, armor.glyph, armor.former.earlier
TURN, END_TURN, CITY, DESIGN, BORN = armor.TURN, armor.TURN + 1, armor.OAK, armor.NEW, 283
SIZE = armor.SIZE
NAME = armor.NEW_NAME
FULL_PAYMENT, ORIGINAL_RESERVE = 19, 714


def fingerprint():
    digest = sha256(armor.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DESIGN_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    design_suite = read_json(armor.CASES)
    design_case, = design_suite['cases']
    if (spec['design_case'], spec['design_archive_sha256'], spec['save_sha256'], spec['start_native_turn'],
            spec['end_native_turn'], spec['city_slot'], spec['city_tile'], spec['design_slot'],
            spec['quoted_full_payment']) != (
            design_case['id'], campaign.digest(DESIGN_ARCHIVE), design_case['input']['save']['sha256'], TURN,
            END_TURN, CITY, [4, 38], DESIGN, FULL_PAYMENT):
        raise ProtocolError('Original TRACE910 production does not match the repeated Workshop source')
    archived = read_json(DESIGN_ARCHIVE)
    source = validate_observations(archived, design_suite)[design_case['id']]
    if archived['repeat'] != 2:
        raise ProtocolError('Original TRACE910 production requires two original Workshop source repeats')
    save, session, primary, _ = armor.sources(folder, design_case['input'])
    return save, session, primary, source


def queue_view(image, vision, paid):
    title = glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK')
    turns = 0 if paid else 8
    items = [title, glyph(image, vision, 'project-turns', (29, 726, 116, 741), (68, 100, 160), f'TURNS: {turns}',
                          alternate='TURNS: O' if paid else None),
             glyph(image, vision, 'mineral-intake', (448, 350, 527, 367), (144, 184, 228), '002-001',
                   alternate='002 - 001'),
             glyph(image, vision, 'mineral-surplus', (722, 351, 757, 367), (176, 212, 235), '+001')]
    for number, name in enumerate(('ENHANCED', 'FUSION SPEEDER', 'PROBE T')):
        top = 639 + number * 15
        items.append(glyph(image, vision, f'project-name-{number}', (10, top, 136, top + 15), (53, 61, 115), name))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {'painted_project_turns': turns}


def map_view(image, vision, completed=False):
    items, _ = earlier.probe.map_paint(image, vision, 2100 + (END_TURN if completed else TURN))
    green = (16, 228, 0)
    items.extend((glyph(image, vision, 'map-capital', (278, 327, 398, 343), green, 'CHILDREN OF EARTH'),
                  glyph(image, vision, 'map-oak', (468, 327, 591, 343), green, 'RESPLENDENT OAK'),
                  glyph(image, vision, 'map-oak-project', (409, 343, 635, 359), green,
                        f'({NAME.upper()})', alternate=f'({NAME.upper()}' + '}')))
    hud = earlier.probe.UNIT_INK
    if completed:
        notice = (60, 148, 124)
        for identity, area, label in (
                ('unit-name-1', (12, 634, 143, 653), 'ENHANCED FUSION'),
                ('unit-name-2', (12, 653, 143, 669), 'SPEEDER PROBE T'),
                ('unit-stats', (12, 670, 143, 683), '(0-2-2*2, ENHANCED)'),
                ('unit-morale', (12, 681, 160, 695), 'HARDENED'),
                ('unit-home', (12, 696, 160, 708), 'RESPLENDENT OAK'),
                ('unit-moves', (12, 710, 160, 723), 'MOVES: 2'),
                ('unit-orders', (12, 723, 160, 740), 'NO ORDERS')):
            items.append(glyph(image, vision, identity, area, hud, label))
        items.append(glyph(image, vision, 'build-message', (260, 575, 757, 612), notice,
                           'RESPLENDENT OAK BUILDS ' + NAME.upper() + '.'))
    else:
        items.append(glyph(image, vision, 'pre-turn-unit-name', (12, 634, 143, 653), hud, 'RECON SPEEDER'))
    return items, {}


def actor_rows(world):
    return [row for row in world['native']['units'] if row['prototype_id'] == DESIGN]


def observe_birth(driver, vision):
    frame = vision.directory / 'birth-settled.png'
    message = None
    previous = None
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        live = original.native(driver)
        if live['turn'] != END_TURN:
            time.sleep(.25)
            continue
        state = armor.free.source.accepted.source.support.original_world(driver, vision.controller, live)
        modal = state['all_faction_diplomacy']['modal']
        if modal != 0:
            if message is None:
                message = modal
                campaign.write_json(vision.directory / 'pending-modal.private.json', state)
                driver.snapshot(vision.directory / 'pending-modal.png')
            time.sleep(.25)
            continue
        try:
            image = replay.screenshot(frame, vision)
            if list(image.size) != SIZE:
                raise ProtocolError('Original TRACE910 birth requires its measured physical viewport')
            items, _ = map_view(image, vision, completed=True)
            camera = armor.free.source.rover.map_camera.camera(driver)
            capital, oak = [row for row in state['queues'] if row['owner'] == 1]
            with closing(original.NativeMemory(driver)) as memory:
                address = memory.address(armor.facility.production.BASE_TABLE + armor.CAPITAL * armor.facility.production.BASE_STRIDE)
                bits = memory.read(address + armor.facility.FACILITY_OFFSET, armor.facility.FACILITY_LENGTH)
                facilities = [identity for identity in range(1, 70) if bits[identity // 8] & (1 << (identity % 8))]
            world = prior.traced_world(state)
            actor, = actor_rows(world)
            record = {'id': 'birth-settled', 'native_turn': live['turn'], 'modal': modal, 'capital': capital, 'oak': oak,
                      'all_faction_energy': city.energy.balances(driver), 'native_design_registry': state['prototype_registry'],
                      'viewport_size': SIZE, 'locations': prior.location_set(items), 'world': world, 'camera': camera,
                      'actor': actor, 'capital_installed_facilities': facilities, 'birth_viewport_point': armor.baseline.prior_case.flight.projection(
                          [actor['x'], actor['y']], camera, live['map']['width'])}
            if record == previous:
                campaign.write_json(vision.directory / 'birth-settled.private.json', {'state': state, 'observation': record})
                return record
            previous = record
        except (VisionError, ValueError) as fault:
            message = str(fault)
            previous = None
        time.sleep(.25)
    raise ProtocolError(f'Original TRACE910 live enhanced Probe Team birth did not settle: {message}')


def run_prefix(driver, vision, reference):
    def point(label, painter, modal=0, parts=None):
        return vision.observe(driver, label, painter, modal, parts)

    def workshop_point(label, parts):
        return point(label, lambda image: armor.workshop(driver, image, vision, label), 1, parts)

    def map_view(image):
        items, extra = earlier.probe.map_paint(image, vision, 3011)
        color = (16, 228, 0)
        items.extend((glyph(image, vision, 'map-capital', (470, 423, 589, 439), color, 'CHILDREN OF EARTH'),
                      glyph(image, vision, 'map-oak', (662, 423, 784, 439), color,
                            'RESPLENDENT OAK', alternate='RESPLENUENT OAK')))
        return items, extra

    def key(current, control, name):
        original.base.raw_key(driver, name)
        current['input'] = {'control': control, 'key': name}

    current = point('load-settled', map_view)
    key(current, 'design-workshop', 'u')
    current = workshop_point('workshop', armor.START)
    city.click(driver, current, 'roster-1', (132, 730))
    current = workshop_point('fusion-probe', armor.PROBE)
    city.click(driver, current, 'ability-1', (727, 308))
    current = point('ability-picker', lambda image: armor.abilities(image, vision, 0), 2, armor.PROBE)
    city.click(driver, current, 'option-4', (390, 420))
    current = point('algorithmic-focused', lambda image: armor.abilities(image, vision, 4), 2, armor.PROBE)
    city.click(driver, current, 'ok', (359, 453))
    current = workshop_point('algorithmic-draft', armor.ENHANCED)
    city.click(driver, current, 'ability-1', (727, 308))
    current = point('algorithmic-reopened', lambda image: armor.abilities(image, vision, 0), 2, armor.ENHANCED)
    city.click(driver, current, 'cancel', (663, 453))
    current = workshop_point('ability-dialog-cancelled', armor.ENHANCED)
    city.click(driver, current, 'apply', (295, 499))
    applied = workshop_point('algorithmic-applied', armor.ENHANCED)
    city.click(driver, applied, 'done', (295, 525))
    current = point('workshop-done', map_view)
    key(current, 'base-locator', 'ctrl+b')
    current = point('base-locator', lambda image: (earlier.locator_view(image, vision, 'children'), {}), 1)
    city.click(driver, current, 'oak', (260, 320))
    current = point('locator-oak-selected', lambda image: (earlier.locator_view(image, vision, 'oak'), {}), 1)
    city.click(driver, current, 'zoom', (567, 354))
    current = point('oak-city', lambda image: armor.city_view(image, vision))
    city.click(driver, current, 'change', (187, 724))
    current = point('oak-choose-production', lambda image: armor.catalogue(image, vision, armor.native_options(driver), 15), 1)
    city.click(driver, current, 'option-8', (632, 231))
    focus = point('oak-enhanced-focus', lambda image: armor.catalogue(image, vision, armor.native_options(driver), 8), 1)
    expected = reference['trace'][:len(vision.trace)]
    if vision.trace[:-1] != expected[:-1] or focus != {key: value for key, value in expected[-1].items() if key != 'input'}:
        raise ProtocolError('Original TRACE910 funded production prefix differs before confirming production')
    return applied, focus, [row['id'] for row in vision.trace]


def hurry_quote(image, vision, selected):
    items = [glyph(image, vision, 'hurry-title', (390, 298, 633, 317), paint.BLUE, 'OPERATIONS DIRECTOR'),
             glyph(image, vision, 'hurry-message-1', (207, 325, 824, 345), paint.BLUE,
                   f'RESPLENDENT OAK CAN COMPLETE {NAME.upper()} RAPIDLY AT AN ENERGY'),
             glyph(image, vision, 'hurry-message-2', (207, 346, 812, 365), paint.BLUE,
                   f'COST OF {FULL_PAYMENT}. WE HAVE {ORIGINAL_RESERVE} ENERGY CREDITS IN RESERVE.')]
    choices = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {FULL_PAYMENT} ENERGY CREDITS.'),
               ('partial', 'MAKE PARTIAL PAYMENT.'))
    for index, (identity, label) in enumerate(choices):
        top = 376 + index * 22
        active = image.getpixel((800, top + 8)) in city.locator.SELECTED
        if active != (identity == selected):
            raise VisionError('Original Enhanced Fusion Speeder Probe Team full Hurry focus has not settled')
        items.extend(city.control(image, vision, identity, label, (210, top - 2, 812, top + 22),
                                  (216, top + 2, 480, top + 19), selected=active))
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': FULL_PAYMENT, 'reserve': ORIGINAL_RESERVE, 'selected': selected}}


def run_production(driver, vision, reference):
    applied, focused, prefix = run_prefix(driver, vision, reference)
    city.click(driver, focused, 'ok', (561, 515))
    queued = vision.observe(driver, 'enhanced-queued', lambda image: queue_view(image, vision, paid=False))
    city.click(driver, queued, 'hurry', (187, 746))
    offer = vision.observe(driver, 'full-hurry-offer', lambda image: hurry_quote(image, vision, 'never-mind'), 1)
    city.click(driver, offer, 'spend', (328, 408))
    spend = vision.observe(driver, 'full-hurry-focused', lambda image: hurry_quote(image, vision, 'spend'), 1)
    if (spend['all_faction_energy']['player:1'], spend['oak']['project'], spend['oak']['minerals']) != (
            ORIGINAL_RESERVE, DESIGN, 32) or spend['world'] != offer['world']:
        raise ProtocolError('Original TRACE910 full payment guard differs before confirmation')
    city.click(driver, spend, 'ok', (510, 460))
    paid = vision.observe(driver, 'full-hurry-paid', lambda image: queue_view(image, vision, paid=True))
    city.click(driver, paid, 'close-city', (648, 524))
    pending = vision.observe(driver, 'pending-turn', lambda image: map_view(image, vision))
    pending['camera'] = armor.free.source.rover.map_camera.camera(driver)
    pending['oak_viewport_point'] = armor.baseline.prior_case.flight.projection(
        [4, 38], pending['camera'], pending['world']['native']['map']['width'])
    city.click(driver, pending, 'turn-complete', (890, 584))
    completed = observe_birth(driver, vision)
    return [applied, focused, queued, offer, spend, paid, pending, completed], prefix


def nearest_hive_targets(world, origin):
    native = world['native']
    width = native['map']['width']
    result = {}
    for group in ('units', 'bases'):
        rows = []
        for row in native[group]:
            if row['owner'] != 2:
                continue
            dx = abs(row['x'] - origin[0])
            dy = abs(row['y'] - origin[1])
            steps = (min(dx, width - dx) + dy) // 2
            rows.append({'native_slot': row['runtime_id'], 'owner': row['owner'], 'tile': [row['x'], row['y']],
                         'coordinate_step_lower_bound': steps})
        least = min(row['coordinate_step_lower_bound'] for row in rows)
        result[group] = [row for row in rows if row['coordinate_step_lower_bound'] == least]
    return result


def verify(trace):
    applied, focus, queued, offer, spend, paid, pending, completed = trace
    before_oak = {'base_slot': CITY, 'owner': 1, 'tile': [4, 38], 'project': -11, 'waiting': [], 'minerals': 32}
    queued_oak = {**before_oak, 'project': DESIGN}
    funded_oak = {**queued_oak, 'minerals': 40}
    born_oak = {**queued_oak, 'minerals': 1}
    expected_oak = [before_oak] * 2 + [queued_oak] * 3 + [funded_oak] * 2 + [born_oak]
    if ([row['oak'] for row in trace] != expected_oak or
            any(row['capital'] != applied['capital'] or row['capital_installed_facilities'] != [1, 3, 4, 6, 7, 29]
                for row in trace)):
        raise ProtocolError('Original TRACE910 city project, stock, or installations differ around birth')
    initial = focus['world']
    for point in (queued, offer, spend, paid, pending):
        funded = point in (paid, pending)
        city_row = funded_oak if funded else queued_oak
        native, diplomacy = initial['native'], initial['diplomacy']
        bases = [{**row, 'project_id': DESIGN, 'raw_minerals': city_row['minerals']}
                 if row['runtime_id'] == CITY else row for row in native['bases']]
        relations = diplomacy['relationships']
        balances = {**focus['all_faction_energy']}
        if funded:
            balance = ORIGINAL_RESERVE - FULL_PAYMENT
            balances['player:1'] = balance
            relations = {**relations, 'player:1': {**relations['player:1'], 'energy': balance}}
        expect = {**initial, 'native': {**native, 'bases': bases},
                  'queues': [city_row if row['base_slot'] == CITY else row for row in initial['queues']],
                  'diplomacy': {**diplomacy, 'modal': point['modal'], 'relationships': relations}}
        if point['world'] != expect or point['all_faction_energy'] != balances:
            raise ProtocolError(f"Original TRACE910 changed outside the measured production scope at {point['id']}")
    if (offer['quote']['selected'], spend['quote']['selected'], offer['quote']['cost'], spend['quote']['reserve']) != (
            'never-mind', 'spend', FULL_PAYMENT, ORIGINAL_RESERVE):
        raise ProtocolError('Original TRACE910 observed full-payment quote differs')
    actor = {'runtime_id': BORN, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': DESIGN, 'prototype_name': NAME,
             'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': CITY}
    design = next(row for row in applied['native_design_registry'] if row['slot'] == DESIGN)
    if (any(actor_rows(row['world']) for row in trace[:-1]) or actor_rows(completed['world']) != [actor] or
            completed['world']['selection'] != {'mode': 1, 'selected_native_slot': BORN} or
            (design['flags'], design['prototyped'], design['abilities']) != (261, True, armor.ENHANCEMENT) or
            any(row['native_design_registry'] != applied['native_design_registry'] for row in trace)):
        raise ProtocolError('Original TRACE910 funded newborn or enhanced design continuity differs')
    if (completed['all_faction_energy']['player:1'], completed['all_faction_energy']['player:2']) != (697, 0):
        raise ProtocolError('Original TRACE910 settled treasuries differ after the ordinary production turn')
    proximity = nearest_hive_targets(completed['world'], [actor['x'], actor['y']])
    return {'native_actor': actor, 'design_used_by_actor': design, 'ordinary_turns': 1,
            'full_payment': FULL_PAYMENT, 'treasury_after_payment': paid['all_faction_energy']['player:1'],
            'oak_before_payment': queued_oak, 'oak_before_turn': funded_oak, 'oak_after_birth': born_oak,
            'nearest_hive_targets': proximity}


def capture(args, spec, directory):
    save, session, primary, reference = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE910 production replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), armor.EnhancedProbeVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE910 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE910 production requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE910 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE910 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2100 + TURN)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != reference['load']:
            raise ProtocolError('Original TRACE910 Load differs from its repeated Workshop source')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        vision.primary = primary
        trace, prefix = run_production(driver, vision, reference)
        outcome = verify(trace)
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
        raise ProtocolError('Undeclared original TRACE910 enhanced Probe Team funded production case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE910 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE910 enhanced Probe Team funded production adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE910 enhanced Probe Team funded production failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
