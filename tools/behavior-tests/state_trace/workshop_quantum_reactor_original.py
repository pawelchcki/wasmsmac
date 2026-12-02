#!/usr/bin/env python3
"""Observe original Reactor Workshop availability around campaign Quantum Power."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from state_trace import workshop_t1070_dome_queue_original as dome
from state_trace import workshop_quantum_protected_load as protected
from ui import workshop_fusion_original as fusion
from ui import workshop_nested_locations_original as nested
from ui import workshop_trace_original as stock
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-quantum-reactor'
CONTRACT = 'reference.workshop_quantum_reactor.v1'
CASEFILES = {scope: HERE / 'cases' / f'{STEM}-{scope}.json' for scope in (1170, 1180)}
DOCUMENT = HERE / f'{STEM}-contract.md'
SIZE = [1024, 768]
QUANTUM_POWER, OLD, TRANCE, RECON = 25, 71, 72, 73
CAPITAL, OAK = [0, 38], [4, 38]
original, prior, replay, campaign, paint, require = dome.original,dome.prior,dome.replay,dome.campaign,dome.paint,dome.require
support = dome.former.free.source.accepted.source.support
probe = dome.former.earlier.probe
geometry = fusion.geometry


def fingerprint():
    digest = sha256((dome.fingerprint() + fusion.fingerprint() + nested.fingerprint()).encode('ascii'))
    for path in (Path(__file__), Path(protected.__file__), DOCUMENT, *CASEFILES.values()):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    save = spec['save']
    source = replay.private_source(folder / 'saves' / save['name'], save['sha256'])
    names = ('session.private.json', f"save-{spec['milestone']}.private.json", 'milestone.private.json')
    session, receipt, milestone = (read_json(replay.private_source(folder / name, digest))
                                   for name, digest in zip(names, spec['original_receipts'], strict=True))
    require(source.stat().st_size == save['byte_count'] and session['seed'] == 1 and session['viewport'] == SIZE and
            all(receipt[key] == save[key] for key in ('sha256', 'byte_count', 'native_turn')) and
            (milestone['native_turn'], Path(receipt['path']).name) == (save['native_turn'], save['name']),
            'Original read-only Quantum Workshop source receipts differ')
    return source, session, milestone['state']


def centre(box):
    l, t, r, b = box
    return [(l + r) // 2, (t + b) // 2]


def attach_click(driver, row, identity, point=None):
    items = row['locations']['elements']
    if point is None:
        control, = (element for element in items if element['id'] == identity)
        point = centre(control['bounds'])
    sequence = driver.message_sequence
    row['input'] = dome.click_object(driver, items, identity, point)
    message = read_json(Path(driver.log.name).parent / f'control-message-{sequence}.json')
    require((message['ok'], message['point'], message['messages'], message['target']['origin'], message['target']['title']) ==
            (True, point, [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"), 'Original Workshop click delivery differs')
    row['input'].update(messages=message['messages'], window_title=message['target']['title'])


def attach_key(driver, row, control, key):
    original.base.raw_key(driver, key)
    row['input'] = {'control': control, 'key': key}


def source_recipes(state):
    return [recipe for recipe in state['prototype_registry'] if recipe['slot'] in (OLD, TRANCE, RECON)]


def world_scope(world, balances):
    return {key: world[key] for key in ('native', 'queues', 'prototype_registry', 'world_tiles', 'entity_locations')} | {
        'balances': balances,
        'faction_relationships': world['all_faction_diplomacy']['relationships'],
    }


class QuantumVision(dome.DomeVision):
    def __init__(self, path, spec, sealed):
        super().__init__(path)
        self.spec = spec
        self.sealed = sealed
        self.turn = spec['save']['native_turn']
        self.worlds = {}
        self.trace = []
        self.origin = None

    def read_point(self, driver, name, modal, painter, expected=None):
        path = self.path / f'{name}.png'
        deadline, error, previous = time.monotonic() + 28, None, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            driver.snapshot(path)
            native = original.native(driver)
            world = support.original_world(driver, self.controller, native)
            if (native['turn'], world['all_faction_diplomacy']['modal']) != (self.turn, modal):
                previous = None
                time.sleep(.25)
                continue
            balances = dome.city.energy.balances(driver)
            scope = world_scope(world, balances)
            tech25 = {f"player:{p['id']}": QUANTUM_POWER in p['owned_tech_ids'] for p in native['players']}
            recipes = source_recipes(world)
            before_flags, after_flags = self.spec['recon_view_flags'] or (None, None)
            recon_seen = name in ('quantum-recon', 'quantum-picker', 'quantum-picker-dismissed', 'returned-map')
            flags = after_flags if recon_seen else before_flags
            expected_recipes = [{**entry, 'flags': flags} if entry['slot'] == RECON else entry
                                for entry in source_recipes(self.sealed)]
            require([p['id'] for p in native['players']] == list(range(1, 8)) and recipes == expected_recipes and
                    tech25 == {f"player:{p['id']}": QUANTUM_POWER in p['owned_tech_ids'] for p in self.sealed['native']['players']} and
                    tech25['player:1'] == self.spec['quantum_power_owned'],
                    'Original loaded Quantum research and Workshop recipe guards differ')
            invariant = {**scope, 'prototype_registry': [
                {**entry, 'flags': before_flags} if entry['slot'] == RECON else entry for entry in scope['prototype_registry']
            ]}
            require(self.origin is None or invariant == self.origin,
                    'Original Workshop changed guarded faction, city, unit, map or component state')
            with closing(original.NativeMemory(driver)) as memory:
                visible = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
                draft = stock.read_draft(memory, 1) if visible else None
            if (visible, draft) != (modal > 0, expected):
                previous = None
                error = f'observed draft {draft}'
                time.sleep(.25)
                continue
            image = replay.screenshot(path, self)
            require(list(image.size) == SIZE, 'Original Workshop requires the physical 1024 by 768 viewport')
            try:
                elements, extra = painter(image, draft)
            except VisionError as fault:
                previous = None
                error = str(fault)
                time.sleep(.25)
                continue
            city = [row for row in world['queues'] if row['owner'] == 1]
            require([(p['base_slot'], p['tile']) for p in city] == [(35, CAPITAL), (36, OAK)],
                    'Original capital and Oak identity guards differ')
            counts = Counter(unit['owner'] for unit in native['units'])
            digest = typed_digest(scope)
            row = {'id': name, 'viewport_size': SIZE, 'native_turn': self.turn, 'modal': modal, 'draft': draft,
                   'native_recipe_slots': [p['slot'] for p in recipes], 'native_world_sha256': digest,
                   'guarded_world_sha256': typed_digest(invariant), 'recon_raw_flags': flags, 'city_queues': city,
                   'faction_vehicle_counts': {f'player:{i}': counts[i] for i in range(1, 8)},
                   'all_faction_energy': balances, 'quantum_power_owned': tech25,
                   'locations': prior.location_set(elements), **extra}
            if row == previous:
                self.origin = invariant if self.origin is None else self.origin
                self.worlds[name] = world
                self.trace.append(row)
                campaign.write_json(self.path / f'{name}.private.json', {'observation': row, 'world': world})
                return row
            previous = row
            time.sleep(.25)
        raise ProtocolError(f'Original Quantum Workshop checkpoint {name} did not settle: {error}')


def picker(image, ocr, draft):
    component = fusion.COMPONENT
    pixels = image.load()
    frame = component.painted_frame(pixels)
    elements = [paint.element('picker-frame', 'panel', 'Reactor picker', frame, 'visible-painted-frame')]
    options = []
    for row, column, box in component.cell_frames(pixels, frame):
        left, top, right, bottom = box
        identity = f'reactor-{column + 1}'
        label_lines = [component.read_ink(image, (left + 3, start, right - 3, end), stock.PICKER_LABEL, ocr)
                       for start, end in ((top + 2, top + 13), (top + 13, top + 25))]
        visible_lines = [(label, ink) for label, ink in label_lines if ink is not None]
        label = ' '.join(text for text, _ in visible_lines) or None
        selected = column + 1 == draft['reactor_id']
        highlighted = pixels[left + 1, top] == fusion.spatial.FRAME_GREEN
        elements.append(paint.element(identity, 'option', label, box, 'painted-frame', 'picker-frame',
                                      row=row, column=column, highlighted=highlighted, selected=selected, enabled=bool(label)))
        art_top = max([top + 20, *(ink[3] + 1 for _, ink in visible_lines)])
        art = fusion.reactor_art(image, (left + 3, art_top, right - 3, bottom - 18), bool(label))
        elements.append(paint.element(f'{identity}-art', 'image', label or 'Reactor silhouette', art,
                                      'painted-illustration-pixels', identity))
        power = None
        if visible_lines:
            for i, (line, ink) in enumerate(visible_lines, 1):
                elements.append(paint.element(f'{identity}-label-{i}', 'text', line, ink, 'glyph-pixels', identity))
            category, value = (fusion.special.glyph(image, ocr, f'{identity}-{suffix}', region, stock.WORKSHOP_TEXT, identity)
                               for suffix, region in (
                                   ('power-label', (left + 2, bottom - 18, right - 20, bottom - 2)),
                                   ('power-value', (right - 13, bottom - 18, right - 2, bottom - 2))))
            if category['label'] != 'POWER' or not value['label'].isdigit():
                raise VisionError('Original Reactor picker power glyphs differ')
            power = int(value['label'])
            elements.extend((category, value))
        options.append({'reactor_id': column + 1, 'label': label, 'power': power, 'selected': selected,
                        'highlighted': highlighted, 'available': bool(label)})
    return elements, {'reactor_options': options}


def roster(image, ocr):
    controls, entries = [], []
    for cell in nested.roster_cells(image, image.load()):
        identity = f"roster-{cell['column']}"
        l, t, r, _ = cell['bounds']
        marker = stock.label_mask(image, (l + 3, t + 2, r - 2, t + 15), nested.ROSTER_GLYPH, ocr)
        try:
            text = stock.read_label(marker, ocr)
        except VisionError:
            text = None
        # Only the calibratable target labels identify controls in this route.
        label = '9. TRANCE' if text in ('0. TRANCE', '9. TRANCE') else '10. RECON' if text in ('10, RECON', '10. RECON') else None
        controls.append(paint.element(identity, 'option', label, cell['bounds'], 'painted-frame', 'workshop',
                                      selected=cell['highlighted']))
        if cell['glyph_bounds'] is not None:
            ink = nested.measure_glyph(image, (l + 3, t + 2, r - 2, t + 15), nested.ROSTER_GLYPH)
            if ink:
                controls.append(paint.element(f'{identity}-label', 'text', label, ink, 'glyph-pixels', identity))
        entries.append({'id': identity, 'column': cell['column'], 'label': label, 'selected': cell['highlighted']})
    return controls, entries


def workshop(driver, image, vision, draft, spec):
    ocr = vision.vision
    pixels = image.load()
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, ocr)
    elements = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, local in native.items():
        client = geometry.geometry.translate_rect(local, x, y)
        caption = identity.replace('-', ' ').upper()
        if identity in geometry.geometry.CARDS:
            area = geometry.geometry.card_frame(client)
            if tuple(area) not in cards:
                raise VisionError(f'Original Workshop card {identity} lost its painted outline')
            elements.append(paint.element(identity, 'card', caption, area, 'native-rect-and-paint', 'workshop'))
        elif identity in buttons:
            if buttons[identity] != client:
                raise VisionError(f'Original Workshop button {identity} differs from its native rectangle')
            l, t, r, b = client
            elements.extend((paint.element(identity, 'button', caption, client, 'native-rect-and-paint', 'workshop'),
                             dome.glyph(image, vision, f'{identity}-label', (l + 3, t + 2, r - 3, b - 2),
                                        paint.BLACK, caption, identity)))
        else:
            elements.append(paint.element(identity, 'button', caption, client, 'native-rect', 'workshop', visible=False))
    component = fusion.COMPONENT
    for identity, area in (('chassis', (248, 236, 344, 259)), ('weapon-slot', (248, 320, 344, 355)),
                           ('armor', (248, 413, 344, 449)), ('ability-1', (680, 318, 775, 355)),
                           ('ability-2', (680, 412, 775, 445))):
        elements.append(paint.element(f'{identity}-current-label', 'text', None,
                                      paint.bounds(image, area, {stock.WORKSHOP_TEXT}), 'glyph-pixels', identity))
    for identity, scope, text in (('title', (380, 580, 651, 616), 'DESIGN WORKSHOP'),
                                  ('draft-status', (350, 650, 678, 674), spec['status']),
                                  ('preview-name', (369, 204, 655, 226), spec['name'])):
        elements.append(dome.glyph(image, vision, identity, scope, stock.WORKSHOP_TEXT, text, 'workshop'))
    red = (255, 0, 0)
    if spec['draft']:
        cost = dome.glyph(image, vision, 'preview-cost', (440, 225, 584, 241), red, f"COST: {spec['cost']}!", 'workshop')
        title = f"PROTOTYPE COST: {spec['cost']}!"
        prototype_region = (391, 241, 622, 258)
        caption, _ = component.read_ink(image, (391, 241, 548, 258), red, ocr)
        glyphs = [stock.label_mask(image, area, red, ocr) for area in ((521, 225, 552, 241), (558, 241, 587, 258))]
        if caption != 'PROTOTYPE COST' or any(mask is None for mask in glyphs) or glyphs[0].tobytes() != glyphs[1].tobytes():
            raise VisionError('Original draft prototype quote does not match the independently read cost glyphs')
        prototype = paint.element('preview-prototype', 'text', title, paint.bounds(image, prototype_region, {red}),
                                  'glyph-pixels', 'workshop')
    else:
        amount = stock.read_quote(image, ocr)
        if amount != spec['cost']:
            raise VisionError(f'Original registered preview quote differs: {amount}')
        cost = paint.element('preview-cost', 'text', f'COST: {amount}', paint.bounds(image, (440, 225, 584, 241),
                                                                                   {stock.WORKSHOP_TEXT}), 'glyph-pixels', 'workshop')
        prototype = dome.glyph(image, vision, 'preview-prototype', (391, 241, 622, 258), stock.WORKSHOP_TEXT,
                               'PROTOTYPE COMPLETE', 'workshop')
    elements.extend((cost, prototype))
    ink_labels = [component.read_ink(image, (680, t, 777, b), stock.PICKER_LABEL, ocr)
                  for t, b in ((224, 235), (235, 246))]
    ink_labels = [(label, ink) for label, ink in ink_labels if ink is not None]
    reactor = ' '.join(text for text, _ in ink_labels)
    heading, power = (fusion.special.glyph(image, ocr, identity, area, stock.WORKSHOP_TEXT, 'reactor')
                      for identity, area in (('reactor-heading', (676, 172, 783, 191)), ('reactor-power', (680, 246, 777, 258))))
    if heading['label'] != 'REACTOR' or power['label'] != f"POWER {draft['reactor_id']}" or reactor != spec['reactor']:
        raise VisionError(f'Original Workshop Reactor text differs: {reactor} / {power["label"]}')
    elements.extend((heading, power))
    for i, (label, ink) in enumerate(ink_labels, 1):
        elements.append(paint.element(f'reactor-name-{i}', 'text', label, ink, 'glyph-pixels', 'reactor'))
    art = fusion.reactor_art(image, (679, 191, 777, ink_labels[0][1][1]), True)
    elements.append(paint.element('reactor-illustration', 'image', reactor, art, 'painted-illustration-pixels', 'reactor'))
    records, roster_cells = roster(image, ocr)
    elements.extend(records)
    preview = {'name': spec['name'], 'status': spec['status'], 'cost_minerals': spec['cost'],
               'reactor': reactor, 'power': draft['reactor_id'], 'prototype_text': prototype['label']}
    return elements, {'preview': preview, 'roster': roster_cells,
                      'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}}


def expected_draft(slot, chassis, weapon, armor, reactor, abilities=0):
    return {'slot': slot, 'chassis_id': chassis, 'weapon_id': weapon, 'armor_id': armor, 'reactor_id': reactor,
            'ability_flags': abilities, 'custom_name': ''}


def route(driver, vision):
    after = vision.spec['milestone'] == 1180
    year = 2100 + vision.turn
    latest = 3 if after else 2
    seen = 74 if after else 73
    fusion_label, quantum_label = 'FUSION REACTOR', 'QUANTUM CHAMBER'
    initial = expected_draft(seen, 1, 8, 1, latest)
    trance = expected_draft(72, 0, 0, 0, 1, 262144)
    recon = expected_draft(73, 2, 1, 0, 3)
    preview_initial = {'name': 'SHARD SPEEDER' if after else 'SHARD ROVER', 'draft': True,
                       'status': f'DESIGNING NEW UNIT (SLOT #{seen - 63})',
                       'cost': 40 if after else 72, 'reactor': quantum_label if after else fusion_label}
    preview_trance = {'name': 'TRANCE SCOUT INFANTRY', 'draft': False, 'status': 'EXAMINING PREVIOUS DESIGN',
                      'cost': 8, 'reactor': 'FISSION PLANT'}
    preview_recon = {**preview_trance, 'name': 'RECON HOVERTANK', 'cost': 40, 'reactor': quantum_label}

    def map_view(image, _):
        rows, _ = probe.map_paint(image, vision, year)
        ink = (16, 228, 0)
        for identity, area, name in (('capital-label', (468, 328, 584, 343), 'Children of Earth'),
                                     ('oak-label', (663, 328, 789, 344), 'Resplendent Oak')):
            rows.append(paint.element(identity, 'text', name, paint.bounds(image, area, {ink}), 'glyph-pixels'))
        camera = dome.former.free.source.rover.map_camera.camera(driver)
        width = vision.sealed['native']['map']['width']
        origin = {key: {'tile_xy': site, 'tile_viewport_point': dome.known.flight.projection(site, camera, width)}
                  for key, site in (('capital', CAPITAL), ('oak', OAK))}
        return rows, {'camera': camera, 'city_projection': origin}

    def card(name, draft, details):
        return vision.read_point(driver, name, 1, lambda im, observed: workshop(driver, im, vision, observed, details), draft)

    def inspect_picker(row, label, wanted):
        attach_click(driver, row, 'reactor')
        point = vision.read_point(driver, f'{label}-picker', 2, lambda im, d: picker(im, vision.vision, d), wanted)
        admitted = [i['reactor_id'] for i in point['reactor_options'] if i['available']]
        highlighted = [i['reactor_id'] for i in point['reactor_options'] if i['highlighted']]
        selected = [i['reactor_id'] for i in point['reactor_options'] if i['selected']]
        require(admitted == list(range(1, latest + 1)) and highlighted == selected == [wanted['reactor_id']],
                'Original Reactor option availability or initial focus differs')
        attach_key(driver, point, 'dismiss-reactor-picker', 'Escape')
        return card(f'{label}-picker-dismissed', wanted, preview_trance if label == 'fission' else preview_recon)

    loaded = vision.read_point(driver, 'loaded-map', 0, map_view)
    attach_key(driver, loaded, 'design-workshop', 'u')
    start = card('workshop-default-draft', initial, preview_initial)
    target, = (r for r in start['roster'] if r['label'] == '9. TRANCE')
    attach_click(driver, start, target['id'])
    selected = card('fission-trance', trance, preview_trance)
    current = inspect_picker(selected, 'fission', trance)
    if after:
        target, = (r for r in current['roster'] if r['label'] == '10. RECON')
        attach_click(driver, current, target['id'])
        selected = card('quantum-recon', recon, preview_recon)
        current = inspect_picker(selected, 'quantum', recon)
    attach_click(driver, current, 'cancel')
    vision.read_point(driver, 'returned-map', 0, map_view)


def capture(args, spec, directory):
    source, session, sealed = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), QuantumVision(directory, spec, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, spec)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        route(driver, vision)
        require(protected.verify_wine_mapping(driver, source, spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['save']['sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace,
                  'registered_recipes_initial': source_recipes(vision.worlds['loaded-map']),
                  'registered_recipes_final': source_recipes(vision.worlds['returned-map'])}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', type=int, choices=CASEFILES, required=True)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASEFILES[args.scope])), 'Undeclared protected Quantum Workshop case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original Quantum Workshop artifacts require owner-only permissions')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original Quantum Workshop source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=CONTRACT),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Quantum Workshop capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
