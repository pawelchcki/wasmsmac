#!/usr/bin/env python3
"""Observe an actual original TRACE850 Silksteel Sentinels prototype birth."""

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
from state_trace import workshop_t850_silksteel_armor_original as armor
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t850-silksteel-production.json'
DOCUMENT = HERE / 'workshop-t850-silksteel-production-contract.md'
DESIGN_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t850-silksteel-armor.json'
original, prior, replay, campaign, paint = armor.original, armor.prior, armor.replay, armor.campaign, armor.paint
city, glyph, earlier = armor.city, armor.glyph, armor.former.earlier
TURN, END_TURN, CAPITAL, DESIGN, BORN = armor.TURN, armor.TURN + 1, armor.CAPITAL, armor.NEW, 193
SIZE = armor.SIZE
NAME = 'Silksteel Sentinels'


def fingerprint():
    digest = sha256(armor.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DESIGN_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    design_suite = read_json(armor.CASES)
    design_case, = design_suite['cases']
    if (spec['design_case'], spec['design_archive_sha256'], spec['save_sha256'], spec['start_native_turn'],
            spec['end_native_turn'], spec['capital_slot'], spec['capital_tile'], spec['design_slot']) != (
            design_case['id'], campaign.digest(DESIGN_ARCHIVE), design_case['input']['save']['sha256'], TURN,
            END_TURN, CAPITAL, [0, 38], DESIGN):
        raise ProtocolError('Original TRACE850 production does not match the repeated Workshop source')
    archived = read_json(DESIGN_ARCHIVE)
    source = validate_observations(archived, design_suite)[design_case['id']]
    if archived['repeat'] != 2:
        raise ProtocolError('Original TRACE850 production requires two original Workshop source repeats')
    save, session, primary, _ = armor.sources(folder, design_case['input'])
    return save, session, primary, source


def queue_view(image, vision):
    title = glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH')
    items = [title, glyph(image, vision, 'project-turns', (29, 726, 116, 741), (68, 100, 160), 'TURNS: 0',
                          alternate='TURNS: O')]
    for number, name in enumerate(('SILKSTEEL', 'SENTINELS')):
        top = 639 + number * 15
        items.append(glyph(image, vision, f'project-name-{number}', (10, top, 136, top + 15), (53, 61, 115), name))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {'painted_project_turns': 0}


def map_view(image, vision, completed=False):
    items, _ = earlier.probe.map_paint(image, vision, 2100 + (END_TURN if completed else TURN))
    green = (16, 228, 0)
    items.extend((glyph(image, vision, 'map-capital', (470, 327, 586, 343), green, 'CHILDREN OF EARTH',
                        alternate="CHILD'EN OF EARTH"),
                  glyph(image, vision, 'map-oak', (664, 328, 790, 343), green, 'RESPLENDENT OAK'),
                  glyph(image, vision, 'map-capital-project', (462, 343, 589, 356), green,
                        '(SILKSTEEL SENTINELS)', alternate='(SILKE.EEL SENTINELS)')))
    if completed:
        notice, hud = (60, 148, 124), earlier.probe.UNIT_INK
        items.append(glyph(image, vision, 'unit-name', (12, 634, 143, 651), hud, NAME.upper(),
                           alternate='SILKSTEE| SENTINELS'))
        items.append(paint.element('build-message', 'text', 'Children of Earth builds Silksteel Sentinels.',
                                   paint.bounds(image, (260, 575, 757, 612), {notice}), 'native-city-and-glyphs'))
        items.extend((glyph(image, vision, 'message-verb', (387, 586, 423, 603), notice, 'BUILDS', 'build-message'),
                      glyph(image, vision, 'message-design', (426, 586, 532, 603), notice,
                            NAME.upper() + '.', 'build-message')))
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
                raise ProtocolError('Original TRACE850 birth requires its measured physical viewport')
            items, _ = map_view(image, vision, completed=True)
            camera = armor.free.source.rover.map_camera.camera(driver)
            capital, oak = [row for row in state['queues'] if row['owner'] == 1]
            world = prior.traced_world(state)
            actor, = actor_rows(world)
            record = {'id': 'birth-settled', 'native_turn': live['turn'], 'modal': modal, 'capital': capital, 'oak': oak,
                      'all_faction_energy': city.energy.balances(driver), 'native_design_registry': state['prototype_registry'],
                      'viewport_size': SIZE, 'locations': prior.location_set(items), 'world': world, 'camera': camera,
                      'actor': actor, 'birth_viewport_point': armor.prior_case.flight.projection(
                          [actor['x'], actor['y']], camera, live['map']['width'])}
            if record == previous:
                campaign.write_json(vision.directory / 'birth-settled.private.json', {'state': state, 'observation': record})
                return record
            previous = record
        except (VisionError, ValueError) as fault:
            message = str(fault)
            previous = None
        time.sleep(.25)
    raise ProtocolError(f'Original TRACE850 live Silksteel birth did not settle: {message}')


def run_prefix(driver, vision, reference):
    def point(label, painter, modal=0, parts=None):
        return vision.observe(driver, label, painter, modal, parts)

    def workshop(label, parts):
        return point(label, lambda image: armor.workshop(driver, image, vision, label), 1, parts)

    def picker(label, first, selected):
        return point(label, lambda image: armor.catalogue(image, vision, armor.native_options(driver), first, selected), 1)

    def key(current, control, name):
        original.base.raw_key(driver, name)
        current['input'] = {'control': control, 'key': name}

    def original_map(image):
        return earlier.probe.map_paint(image, vision, 2100 + TURN)

    current = point('load-settled', original_map)
    key(current, 'design-workshop', 'u')
    current = workshop('workshop', armor.START)
    city.click(driver, current, 'roster-2', (205, 730))
    current = workshop('laser-infantry', armor.INFANTRY)
    city.click(driver, current, 'armor', (295, 402))
    current = point('armor-picker', lambda image: armor.armor(image, vision, (0, 0)), 2, armor.INFANTRY)
    city.click(driver, current, 'cell-0-3', (619, 216))
    current = workshop('silksteel-draft', armor.SILKSTEEL)
    city.click(driver, current, 'armor', (295, 402))
    current = point('silksteel-focused-picker', lambda image: armor.armor(image, vision, (0, 3)), 2, armor.SILKSTEEL)
    key(current, 'dismiss-armor-picker', 'Escape')
    current = workshop('silksteel-picker-dismissed', armor.SILKSTEEL)
    city.click(driver, current, 'apply', (295, 499))
    applied = workshop('silksteel-applied', armor.SILKSTEEL)
    city.click(driver, applied, 'done', (295, 525))
    current = point('workshop-done', original_map)
    key(current, 'base-locator', 'ctrl+b')
    current = point('base-locator', lambda image: (earlier.locator_view(image, vision, 'children'), {}), 1)
    city.click(driver, current, 'zoom', (567, 354))
    current = point('children-city', lambda image: armor.city_view(image, vision))
    city.click(driver, current, 'change', (187, 724))
    current = picker('children-choose-production', 5, 20)
    city.click(driver, current, 'scroll-up', (876, 99))
    current = picker('capital-first-page', 0, 20)
    city.click(driver, current, 'option-3', (583, 136))
    focus = picker('capital-silksteel-focus', 0, 3)
    expected = reference['trace'][:len(vision.trace)]
    if vision.trace[:-1] != expected[:-1] or focus != {key: value for key, value in expected[-1].items() if key != 'input'}:
        raise ProtocolError('Original TRACE850 building prefix differs before confirming production')
    return applied, focus, [row['id'] for row in vision.trace]


def run_production(driver, vision, reference):
    applied, focused, prefix = run_prefix(driver, vision, reference)
    city.click(driver, focused, 'ok', (561, 515))
    queued = vision.observe(driver, 'silksteel-queued', lambda image: queue_view(image, vision))
    city.click(driver, queued, 'close-city', (648, 524))
    pending = vision.observe(driver, 'pending-turn', lambda image: map_view(image, vision))
    pending['camera'] = armor.free.source.rover.map_camera.camera(driver)
    pending['capital_viewport_point'] = armor.prior_case.flight.projection([0, 38], pending['camera'],
                                                                          pending['world']['native']['map']['width'])
    city.click(driver, pending, 'turn-complete', (890, 584))
    completed = observe_birth(driver, vision)
    return [applied, focused, queued, pending, completed], prefix


def verify(trace):
    applied, focus, queued, pending, completed = trace
    original_capital = {'base_slot': CAPITAL, 'owner': 1, 'tile': [0, 38], 'project': -29, 'waiting': [], 'minerals': 49}
    pending_capital = {**original_capital, 'project': DESIGN}
    result_capital = {**pending_capital, 'minerals': 1}
    if ([row['capital'] for row in trace] != [original_capital, original_capital, pending_capital, pending_capital, result_capital]
            or [(row['oak']['project'], row['oak']['minerals']) for row in trace] != [(67, 4)] * 4 + [(67, 5)]):
        raise ProtocolError('Original TRACE850 project or stored minerals differ around birth')
    expected = {**queued['world'], 'diplomacy': {**queued['world']['diplomacy'], 'modal': 0}}
    base_world = focus['world']
    before_capital = base_world['native']['bases'][CAPITAL]
    if (before_capital['runtime_id'] != CAPITAL or before_capital['project_id'] != -29 or
            expected != {**base_world, 'native': {**base_world['native'], 'bases': [
                {**row, 'project_id': DESIGN} if row['runtime_id'] == CAPITAL else row for row in base_world['native']['bases']]},
                         'queues': [pending_capital if row['base_slot'] == CAPITAL else row for row in base_world['queues']],
                         'diplomacy': {**base_world['diplomacy'], 'modal': 0}}
            or pending['world'] != expected):
        raise ProtocolError('Original TRACE850 selection changes more than the active project before the turn')
    actor = {'runtime_id': BORN, 'owner': 1, 'x': 0, 'y': 38, 'prototype_id': DESIGN, 'prototype_name': NAME,
             'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': CAPITAL}
    initial = next(row for row in applied['native_design_registry'] if row['slot'] == DESIGN)
    final = {**initial, 'flags': 5, 'prototyped': True}
    registered = next(row for row in completed['native_design_registry'] if row['slot'] == DESIGN)
    if (any(actor_rows(row['world']) for row in trace[:-1]) or actor_rows(completed['world']) != [actor] or
            completed['world']['selection'] != {'mode': 1, 'selected_native_slot': BORN} or
            registered != final or (initial['flags'], initial['prototyped']) != (1, False) or
            any(row['native_design_registry'] != applied['native_design_registry'] for row in trace[:-1])):
        raise ProtocolError('Original TRACE850 newborn or prototype lifecycle differs')
    energy = [row['all_faction_energy'] for row in trace]
    if (any(balances != energy[0] for balances in energy[:-1]) or
            (energy[0]['player:1'], energy[-1]['player:1'], energy[0]['player:2'], energy[-1]['player:2']) != (1149, 1154, 47, 0)):
        raise ProtocolError('Original TRACE850 treasury differs from the observed ordinary production route')
    return {'native_actor': actor, 'design_before': initial, 'design_after': final, 'ordinary_turns': 1,
            'capital_before_turn': pending_capital, 'capital_after_birth': result_capital}


def capture(args, spec, directory):
    save, session, primary, reference = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE850 production replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), armor.SilksteelVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE850 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE850 production requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE850 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE850 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2100 + TURN)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != reference['load']:
            raise ProtocolError('Original TRACE850 Load differs from its repeated Workshop source')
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
        raise ProtocolError('Undeclared original TRACE850 Silksteel production case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE850 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE850 Silksteel production adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE850 Silksteel production failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
