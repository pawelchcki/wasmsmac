#!/usr/bin/env python3
"""Observe an original Workshop-authored Copter through Hurry, birth and flight."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import first_city_hurry_original as hurry
from ui import spatial
from ui import workshop_copter_original as copter
from ui import workshop_needlejet_flight_original as flight
from ui import workshop_needlejet_refuel_original as refuel
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

CASES = Path(__file__).with_name('cases') / 'design-workshop-copter-sortie.json'
PREFIX = CASES.parent.parent / 'observations/smacx-gog-2.0-design-workshop-copter.json'
PREFIX_SHA = '5e425de4d58d8f240054127f68c170eb70a6115e5fb57218eb40671acd41a7c0'
SLOT = copter.DESIGN_SLOT
SPECIAL = copter.SPECIAL
START = copter.START
GREEN = flight.geometry.GREEN
TEAL = flight.geometry.TEAL
LIME = (0, 255, 0)
YELLOW = (255, 255, 0)
INITIAL_ENERGY = {str(i): n for i, n in enumerate((111, 10, 10, 110, 10, 10, 10), 1)}
BIRTH_ENERGY = {str(i): n for i, n in enumerate((29, 10, 11, 111, 11, 11, 11), 1)}
AWAY_ENERGY = {str(i): n for i, n in enumerate((31, 11, 12, 106, 11, 12, 12), 1)}


def fingerprint():
    digest = sha256((flight.fingerprint() + hurry.fingerprint() + refuel.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, PREFIX, copter.CASES, Path(copter.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def measured_text(image, ocr, identity, area, ink, parent, expected=None):
    actual = text(image, area, ink, ocr, compact=True).replace('’', "'")
    if expected is not None:
        label = ''.join(expected.split())
        aliases = {'ENERGY:30': 'ENEROY:30'}
        if actual not in (label, aliases.get(label)):
            raise VisionError(f'Original {identity} paint differs: {actual!r}')
        actual = expected
    return element(identity, 'text', actual, bounds(image, area, {ink}), 'glyph-pixels', parent)


def quote(image, ocr, focus):
    records = hurry.dialog_header(image, ocr, (194, 283, 829, 488), (204, 293, 821, 323), (398, 298, 625, 316))
    if records[2]['label'] != 'OPERATIONS DIRECTOR':
        raise VisionError('Original Copter Hurry heading is absent')
    records.append(element('quote-body', 'panel', 'Quote text', bounds(image, (204, 322, 821, 374),
                           {SPECIAL.OUTLINE}), 'painted-frame', 'dialog'))
    for index, (box, line) in enumerate((
        ((208, 324, 814, 346), "GAIA'S LANDING CAN COMPLETE TRAINED GUN COPTER RAPIDLY AT AN ENERGY COST OF 82. WE"),
        ((209, 346, 815, 368), 'HAVE 111 ENERGY CREDITS IN RESERVE.'),
    ), 1):
        records.append(measured_text(image, ocr, f'quote-line-{index}', box, SPECIAL.BLUE, 'quote-body', line))
    for index, (top, expected) in enumerate(zip((376, 398, 420), (
        'NEVER MIND.', 'SPEND 82 ENERGY CREDITS.', 'MAKE PARTIAL PAYMENT.',
    ), strict=True)):
        identity = f'option-{index}'
        label = measured_text(image, ocr, f'{identity}-label', (213, top + 3, 460, top + 20),
                              SPECIAL.BLACK, identity, expected)
        focused = image.getpixel((800, top + 8)) in hurry.CHOICE_SELECTED
        if focused != (index == focus):
            raise VisionError('Original Copter Hurry focus has not settled')
        records.extend((element(identity, 'option', label['label'], bounds(image, (207, top - 1, 814, top + 21),
                                spatial.CONTROL_FILL), 'painted-control', 'dialog', selected=focused), label))
    button, ink = SPECIAL.buttons(image, ocr, (('ok', (207, 448, 815, 472), (481, 452, 538, 469)),))
    records.extend((dict(button, parent='dialog'), ink))
    return {'full_cost_energy': 82, 'available_energy': 111, 'selected': focus}, records


def city(image, ocr, paid):
    if not paid:
        records = copter.city_view(image, ocr, True)
        turns = 15
    else:
        records = copter.workshop.city_layout(image, ocr)
        name, ink = copter.production.naval.coastal.stacked_label(image, ocr, (10, 637, 132, 670), (53, 61, 115))
        if name != 'TRAINED GUN COPTER':
            raise VisionError('Original paid city lacks the authored project label')
        records.extend((element('project-name', 'text', name, ink, 'glyph-pixels'),
                        measured_text(image, ocr, 'project-turns', (28, 724, 107, 744),
                                      (68, 100, 160), None, 'TURNS: 0')))
        turns = 0
    credits = 29 if paid else 111
    records.append(measured_text(image, ocr, 'credits', (224, 471, 260, 488), copter.STOCK.WORKSHOP_TEXT,
                                 None, str(credits)))
    return {'project': 'TRAINED GUN COPTER', 'turns': turns, 'credits': credits}, records


def copter_hud(image, ocr, identity, turn, owner_energy):
    home = identity == 'close-gallery'
    damaged = identity == 'confirm-away-turn'
    moves, fuel = (9, '9/10') if not home and not damaged else (10, '10/10')
    coords = (19, 67) if home else (21, 67)
    records = [measured_text(image, ocr, key, region, color, 'flight-hud', expected)
               for key, region, color, expected in (
        ('unit-name', (12, 638, 133, 655), GREEN, 'TRAINED GUN COPTER'),
        ('stats', (12, 654, 131, 669), GREEN, '(1-1-10, TRAINED)'),
        ('experience', (12, 668, 129, 682), GREEN, 'GREEN'),
        ('home-base', (12, 683, 132, 697), GREEN, "GAIA'S LANDING"),
        ('moves', (12, 697, 132, 710), GREEN, f'MOVES: {moves}'),
        ('fuel-caption', (12, 711, 42, 723), GREEN, 'FUEL:'),
        ('visible-fuel', (42, 711, 96, 723), LIME, fuel),
        ('orders', (12, 738, 103, 752) if damaged else (12, 724, 103, 737), GREEN, 'NO ORDERS'),
        ('tile-coordinates', (185, 678, 236, 696), GREEN, f'({coords[0]},{coords[1]})'),
        ('mission-year', (784, 723, 901, 742), TEAL, f'MISSION YEAR {2100 + turn}'),
        ('energy-display', (784, 742, 901, 758), TEAL, f'ENERGY: {owner_energy}'),
    )]
    records.append(measured_text(image, ocr, 'world-city-name', (464, 232, 601, 247), (16, 228, 0),
                                 'flight-hud', "GAIA'S LANDING"))
    records.extend(refuel.painted_turn(image, ocr))
    if damaged:
        records.extend((measured_text(image, ocr, 'damage-caption', (12, 724, 75, 737), GREEN, 'flight-hud',
                                      'DAMAGED:'),
                        dict(measured_text(image, ocr, 'displayed-damage', (75, 724, 110, 737), YELLOW,
                                           'flight-hud', '30%'), rgb=list(YELLOW))))
    if home:
        records.append(measured_text(image, ocr, 'production-notice', (291, 586, 614, 603), TEAL,
                                     'flight-hud', "GAIA'S LANDING BUILDS TRAINED GUN COPTER."))
    return {'moves': moves, 'fuel': fuel, 'damage_percent': 30 if damaged else None, 'tile': list(coords)}, \
        flight.geometry.grouped(records, 'Measured Copter flight HUD', 'flight-hud')


def render(image, vision, step, state):
    if image.size != copter.VIEWPORT:
        raise ProtocolError('Original Copter sortie requires the physical 1024×768 viewport')
    screen, identity, ocr = step['screen'], step['id'], vision.vision
    if screen == 'quote':
        return quote(image, ocr, step['focus'])
    if screen == 'city':
        return city(image, ocr, identity == 'pay-copter-hurry')
    if screen in ('milestone', 'gallery'):
        readouts, records = flight.first_air_gallery(image, ocr, screen)
        action, = (row for row in records if row['id'] == 'action')
        if action['label'] != ('BACK' if screen == 'milestone' else 'CLOSE'):
            raise VisionError('Original Copter first-air gallery action differs')
        return readouts, records
    if screen in ('flight', 'prompt'):
        readouts, records = copter_hud(image, ocr, identity, state['world']['turn'], state['energy']['1'])
        if screen == 'prompt':
            prompt = refuel.confirmation(image, ocr)
            focus = [row['id'] for row in prompt if row.get('selected')]
            if focus != [['cancel', 'yes'][step['focus']]]:
                raise VisionError('Original away turn focus has not settled')
            readouts['confirmation_focus'] = focus[0]
            records.extend(prompt)
        return readouts, records
    vision.require_text(image, (16, 526, 105, 551), 'MENU')
    menu = SPECIAL.glyph(image, ocr, 'menu', (16, 526, 105, 551), (228, 104, 24), None)
    records = [menu]
    if identity == 'hold-starting-scout':
        records.extend(dict(item, parent=None) if item['id'] == 'turn-button' else item
                       for item in refuel.painted_turn(image, ocr))
    return None, records


def native(driver):
    state, designs = flight.live_state(driver, 'map')
    world, amounts = hurry.native_state(driver)
    city = state['human_base']
    shared_world = {**state['world'], 'units': [
        {key: value for key, value in row.items() if key != 'home_base_id'} for row in state['world']['units']
    ]}
    if world != shared_world or amounts['modal_state'] != state['modal_state'] or (
        amounts['project_id'], amounts['raw_minerals']
    ) != (city['project_id'], city['raw_minerals']):
        raise VisionError('Original independent native readers sampled different states')
    state['energy'] = amounts['energy']
    state['design'] = next((row for row in designs if row['slot'] == SLOT), None)
    return state, [row for row in designs if row['slot'] != SLOT]


def validate_native(state, identity, index, trace, initial_world):
    city = state['human_base']
    turn = 3 if index == 12 else 2 if index >= 6 else 1
    minerals = 2 if turn == 3 else 1 if turn == 2 else 24 if index >= 3 else 9
    energy = (AWAY_ENERGY if turn == 3 else {**BIRTH_ENERGY, '1': 30} if index >= 8 else BIRTH_ENERGY
              if turn == 2 else {**INITIAL_ENERGY, '1': 29} if index >= 3 else INITIAL_ENERGY)
    modal = int(index in (1, 2, 6, 7, 10, 11))
    selection = (1, 7) if index >= 8 else (0, -1) if index >= 5 else (1, 0)
    garrison = [0, 7] if 6 <= index <= 8 else [0]
    state_fields = (state['world']['turn'], city['raw_minerals'], state['energy'], state['modal_state'],
                    state['map_selection'], state['garrison'], state['workshop_open'], state['queue_size'], state['design'])
    if state_fields != (turn, minerals, energy, modal, dict(zip(('mode', 'unit_runtime_id'), selection, strict=True)),
                        garrison, False, 0, copter.DESIGN) or city['project_id'] != SLOT:
        raise VisionError(f'Original Copter checkpoint {identity} has not reached its native state')
    aircraft = [row for row in state['world']['units'] if row['prototype_id'] == SLOT]
    if index >= 6:
        expected = {'runtime_id': 7, 'owner': 1, 'x': 21 if index >= 9 else 19, 'y': 67, 'prototype_id': SLOT,
                    'prototype_name': 'Trained Gun Copter', 'damage': 3 if index == 12 else 0, 'order_code': 0,
                    'movement_spent': 3 if 9 <= index <= 11 else 0, 'work': 0, 'home_base_id': 0}
        if aircraft != [expected]:
            raise VisionError(f'Original Copter runtime fields differ at {identity}')
    elif aircraft:
        raise VisionError(f'Original Copter unexpectedly exists at {identity}')
    comparison = None
    if index <= 5:
        comparison = deepcopy(initial_world)
        next(row for row in comparison['bases'] if row['owner'] == 1)['raw_minerals'] = minerals
        if index == 5:
            next(row for row in comparison['units'] if row['runtime_id'] == 0)['order_code'] = 2
    elif index in (7, 10, 11):
        comparison = trace[-1]['world']
    elif index == 9:
        comparison = deepcopy(trace[-1]['world'])
        next(row for row in comparison['units'] if row['runtime_id'] == 7).update(x=21, movement_spent=3)
    if comparison is not None and state['world'] != comparison:
        raise VisionError(f'Original all-player world changed outside its expected transition at {identity}')


def observe(driver, vision, frame, step, index, trace, initial_world, prototypes):
    previous, failure = None, None
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state, existing = native(driver)
            if existing != prototypes:
                raise ProtocolError('Original Copter sortie changed unrelated committed designs')
            validate_native(state, step['id'], index, trace, initial_world)
            with vision.Image.open(frame) as raw:
                image = raw.convert('RGB')
            readouts, records = render(image, vision, step, state)
            point = {'id': step['id'], 'screen': step['screen'], 'input': step['input'], 'readouts': readouts,
                     'locations': {'space': spatial.VIEWPORT_SPACE, 'size': list(image.size), 'elements': records},
                     **state}
            if point == previous:
                return point
            previous = point
        except (VisionError, ValueError) as error:
            previous, failure = None, error
        time.sleep(.24)
    raise ProtocolError(f'Original Copter sortie did not settle at {step["id"]}: {failure}')


def capture(args, directory, spec):
    if sha256(PREFIX.read_bytes()).hexdigest() != PREFIX_SHA:
        raise ProtocolError('Frozen original Copter prefix fingerprint differs')
    accepted = read_json(PREFIX)['observations'][0]['output']
    frozen = {point['id']: point for point in accepted['trace']}
    route = {step['id']: step for step in read_json(copter.CASES)['cases'][0]['input']['steps']}
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        fixture = spec['fixture']
        if fixture['added_starting_energy_bonus'] != 100:
            raise ProtocolError('Original Copter sortie requires the declared 100-credit private bonus')
        sources = hurry.social.prepare_game(driver, 'ecology')
        source = copter.prepare_source(driver, fixture['added_starting_technologies'])
        START.setup(driver, observer, vision, directory, fixture['seed'])
        committed, queued, previous = False, False, None
        for identity in spec['prefix']:
            step = route[identity]
            if previous is not None:
                copter.check_input(previous, step)
            copter.COMPONENT.send_control(driver, step['input'])
            if step['view'] == 'workshop':
                copter.COMPONENT.send_control(driver, ('move', 26, 32))
            committed = committed or step.get('commit_design', False)
            queued = queued or step.get('commit_project', False)
            previous, designs = copter.observe(driver, directory / f'prefix-{identity}.png', vision, step,
                                               committed, queued, frozen[identity]['world'], accepted['initial_prototypes'])
            if previous != frozen[identity]:
                raise ProtocolError(f'Original authored Copter prefix differs at {identity}')
        if previous is None or not (committed and queued):
            raise ProtocolError('Original Copter sortie requires a committed, selected design')
        trace = []
        for index, step in enumerate(spec['steps']):
            identity, control = step['id'], step['input']
            if 'target' in step:
                copter.check_input(trace[-1], step)
            if control == 'hold-units':
                START.timing.hold_units(driver)
                flight.PRODUCTION.opening.wait_turn_complete(driver, vision, directory / f'{identity}-ready.png')
            elif control == 'turn-to-my2102':
                flight.PRODUCTION.opening.next_turn(driver, vision, directory, identity, 2)
            else:
                copter.COMPONENT.send_control(driver, control)
            if identity == 'pay-copter-hurry':
                copter.COMPONENT.send_control(driver, ('move', 26, 32))
            trace.append(observe(driver, vision, directory / f'{identity}.png', step, index, trace,
                                 previous['world'], designs))
            (directory / 'private-progress.json').write_text(json.dumps(trace, indent=2) + '\n')
        metadata = dict(driver.metadata, **sources, gaian_composed_fixture=source,
                        prefix_observation_sha256=PREFIX_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {'verified_prefix': spec['prefix'], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original Copter sortie case')
    original = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='copter-sortie-', dir=args.artifacts))
    print(f'Private original Copter sortie artifacts: {directory}', file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case['input'])
    if fingerprint() != original:
        raise ProtocolError('Original Copter sortie adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=original),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
