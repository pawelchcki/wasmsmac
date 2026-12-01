#!/usr/bin/env python3
"""Measure a real original TRACE980 Tachyon Field production choice at Oak."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_psi_attack_original as combat
from state_trace import t940_oak_robotic_assembly_original as rocky
from state_trace import t970_oak_sale_original as oracle
from state_trace import t980_tachyon_field_contract as contract
from ui import workshop_coastal_foil_original as coast
from ui import workshop_sea_former_original as workshop
from ui import workshop_trace_original as design
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = oracle.original, oracle.prior, oracle.campaign
orbital, paint, rover, aero = oracle.orbital, oracle.paint, oracle.rover, rocky.aero


def fingerprint():
    digest = sha256(oracle.fingerprint().encode())
    for file in (SOURCE, CASES, *(Path(m.__file__) for m in (aero, combat, coast, workshop, design, contract))):
        digest.update(file.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    pin = fixture['source_seal']
    manifest = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def sealed(name, digest):
        if manifest[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE980 input does not match the owner seal')
        return prior.private_source(folder / name, digest)

    pin, settings = (fixture[key] for key in ('save', 'campaign'))
    save = sealed(pin['name'], pin['sha256'])
    receipt = read_json(sealed('save-980.private.json', pin['receipt_sha256']))
    session = read_json(sealed('session.private.json', settings['session_sha256']))
    pin_world = fixture['source_world']
    source = read_json(sealed(pin_world['name'], pin_world['sha256']))['state']
    if (save.stat().st_size != pin['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != pin[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [980, 3081] or
            any(session[k] != settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            source['native']['turn'] != pin['native_turn'] or
            (len(source['native']['bases']), len(source['native']['units'])) != (40, 571)):
        raise ProtocolError('Original TRACE980 save or native world differs')
    return save, session, source


def key(driver, point, value):
    point['key_input'] = {'key': value}
    original.base.raw_key(driver, value)


def capital_view(image, trace):
    items, extra = aero.city_paint(image, trace, False)
    rows = (('headquarters', 'HEADQUARTERS', 'HEADOUARTERS'), ('recycling-tanks', 'RECYCLING TANKS', None),
            ('perimeter-defense', 'PERIMETER DEFENSE', None), ('recreation-commons', 'RECREATION COMMONS', None),
            ('energy-bank', 'ENERGY BANK', None), ('hab-complex', 'HAB COMPLEX', 'HAB COMOLEX'),
            ('aerospace-complex', 'AEROSPACE COMPLEX', 'AEROSOACE COMOLEX'))
    for i, (identity, label, alternate) in enumerate(rows):
        top = 124 + i * 14
        items.append(prior.glyph(image, trace, 'capital-' + identity, (712, top, 845, top + 14),
                                 (59, 111, 128), label, parent='facilities-pane', alternate=alternate))
    return items, extra


def capital_city(driver, trace, point):
    orbital.pointer(driver, point, 'world-map', (800, 657))
    target = trace.fixture['capital']['tile_xy']
    width = trace.fixture['campaign']['width']

    def located(image):
        items, _ = aero.earth.map_view(image, trace, 3081)
        center_x, center_y = aero.fungus.capital.projected_point(rover.map_camera.camera(driver), target, width)
        label = prior.glyph(image, trace, 'capital-label', (center_x - 55, center_y + 17, center_x + 55, center_y + 29),
                            aero.MAP_GREEN, 'CHILDREN OF EARTH', alternate='CHILDRERI OF EARTH')
        return [*items, label], {'capital_center_xy': [center_x, center_y]}

    anchor = trace.measured(driver, 'capital-located', located)
    hit = anchor['capital_center_xy']
    label, = (row for row in anchor['locations']['elements'] if row['id'] == 'capital-label')
    if not (label['bounds'][0] <= hit[0] < label['bounds'][2] and label['bounds'][1] - hit[1] < 55):
        raise VisionError('Original capital glyph and its camera-derived tile center do not agree')
    driver.click(*hit)
    anchor['pointer_input'] = {'click_viewport_point': hit, 'target_tile_xy': target}
    return trace.measured(driver, 'capital-before', lambda im: capital_view(im, trace))


def catalogue(driver, trace, current, city_key):
    target = trace.fixture['target']
    slot = current[city_key]['native_slot']
    orbital.pointer(driver, current, 'change', (187, 724))

    def observe(image, focus=None):
        items, details = aero.measure_picker(driver, image, trace, slot, focus)
        selection = details['catalogue']
        found = [i for i, option in enumerate(selection['options']) if option['label'] == target]
        if found:
            index, = found
            card, = (item for item in items if item['id'] == f'option-{index}')
            x, y, right, _ = card['bounds']
            title = paint.text(image, (x + 4, y + 6, right - 4, y + 33), (232, 212, 140), trace.vision)
            estimate = paint.text(image, (x + 4, y + 80, right - 4, y + 93), aero.picker.DETAIL_COLOR, trace.vision)
            if (title, estimate) != ('TACHYON FIELD', '-NO MINERALS-'):
                raise VisionError('Original Tachyon card title or estimate differs from native choice')
        details.update(scoped_city=city_key, target_indices=found)
        return items, details

    initial = trace.measured(driver, city_key + '-picker', observe)
    key(driver, initial, 'Home')

    def at_home(image):
        items, details = observe(image)
        if details['catalogue']['first_index'] != 0:
            raise VisionError('Original Choose Production Home has not settled on the first page')
        return items, details

    first = trace.measured(driver, city_key + '-picker-home', at_home)
    if first['catalogue']['options'] != initial['catalogue']['options']:
        raise ProtocolError('Original opening page changed the native production catalogue')
    target_indices = first['target_indices']
    if target_indices:
        idx, = target_indices
        current = first if idx < first['catalogue']['visible_capacity'] else initial
        if not any(row['id'] == f'option-{idx}' for row in current['locations']['elements']):
            raise ProtocolError('Original Tachyon card is on an unobserved page')
        if current is initial:
            raise ProtocolError('Original current fixture needs a separate measurable return to its initial page')
        oracle.click_center(driver, current, f'option-{idx}')
        first = trace.measured(driver, city_key + '-tachyon-focused', lambda image: observe(image, target))
    oracle.click_center(driver, first, 'cancel')
    reader = (lambda im: rocky.view(im, trace, True)) if city_key == 'city' else (lambda im: capital_view(im, trace))
    returned = trace.measured(driver, city_key + '-returned', reader)
    if returned[city_key]['project'] != current[city_key]['project']:
        raise ProtocolError('Original Cancel did not return to the saved stockpile project')
    return returned, target_indices


def design_snapshot(driver):
    with closing(original.NativeMemory(driver)) as memory:
        modal = memory.image_word(design.MODAL_STATE, signed=True)
        visible = memory.image_word(design.DESIGN_WINDOW + design.WINDOW_STATE) & 1
        draft = design.read_draft(memory, 1) if visible else None
        definitions = []
        for index in range(14):
            component = combat.ARMOR_TABLE + index * combat.COMPONENT_STRIDE
            name = memory.text(memory.image_word(component))
            rating = int.from_bytes(memory.read(memory.address(component + 8), 1), 'little', signed=True)
            definitions.append({'id': index, 'name': name, 'rating': rating})
        return modal, draft, definitions


def workshop_view(image, trace):
    blue = design.WORKSHOP_TEXT
    items = [prior.glyph(image, trace, 'workshop-title', (380, 580, 651, 616), blue, 'DESIGN WORKSHOP')]
    for identity, area in (('status', (286, 643, 744, 676)), ('preview-name', (380, 197, 645, 226)),
                           ('armor-metric', (248, 437, 347, 450))):
        text = paint.text(image, area, blue, trace.vision)
        items.append(paint.element(identity, 'text', text, paint.bounds(image, area, {blue}), 'glyph-pixels'))
    cards = sorted((box for box in coast.geometry.painted_cards(image.load()) if box[0] < 350), key=lambda box: box[1])
    if len(cards) != 3:
        raise VisionError('Original late Workshop component frames are incomplete')
    for card, (identity, title) in zip(cards, (('chassis', 'CHASSIS'), ('equipment', 'WEAPON'),
                                                ('armor', 'SHIELDING')), strict=True):
        x, y, right, _ = card
        items.extend((paint.element(identity, 'card', title, list(card), 'painted-frame'),
                      prior.glyph(image, trace, identity + '-title', (x + 5, y + 3, right - 5, y + 20),
                                  blue, title, parent=identity)))
    area = (455, 222, 580, 242)
    red = (255, 0, 0)
    ink = red if red in image.crop(area).getdata() else blue
    cost = paint.text(image, area, ink, trace.vision)
    match = re.fullmatch(r'COST:\s*(\d+)!?', cost)
    if not match:
        raise VisionError(f'Original late Workshop production quote is unclear: {cost}')
    items.append(paint.element('material-quote', 'text', cost, paint.bounds(image, area, {ink}), 'glyph-pixels'))
    items.extend(workshop.painted_button(image, trace.vision, 'apply', (242, 488, 349, 510)))
    items.extend(workshop.painted_button(image, trace.vision, 'done', (242, 514, 349, 536)))
    return items, {'preview_name': next(item['label'] for item in items if item['id'] == 'preview-name'),
                   'cost_minerals': int(match[1]), 'quote_red': ink == red}


def design_surface(driver, trace, image, armor_picker=False):
    modal, draft, definitions = design_snapshot(driver)
    expected = 2 if armor_picker else 1
    if modal != expected or draft is None:
        raise VisionError('Original Workshop or armour picker has not settled')
    if armor_picker:
        rendering = design.read_render(image, modal, trace.vision)
        items = coast.picker_locations(image, trace.vision, 'armor', draft, rendering)
        for option in (row for row in items if row['role'] == 'option'):
            index = option['row'] * 5 + option['column']
            option.update(native_id=index, selected=index == draft['armor_id'])
            if index < len(definitions) and design_name(option['label']) == design_name(definitions[index]['name']):
                option['name_matches_definition'] = True
        preview = {}
    else:
        items, preview = workshop_view(image, trace)
    return items, {'scope': 'workshop-armour-draft', 'workshop_draft': draft,
                   'draft_armor': definitions[draft['armor_id']], 'workshop_preview': preview}


def design_name(name):
    return ''.join(char for char in (name or '').upper() if char.isalnum())


def armour_route(driver, trace, map_point):
    key(driver, map_point, 'u')
    opened = trace.measured(driver, 'workshop-open', lambda im: design_surface(driver, trace, im))
    oracle.click_center(driver, opened, 'armor')
    picker = trace.measured(driver, 'workshop-armor-picker', lambda im: design_surface(driver, trace, im, True))
    options = [item for item in picker['locations']['elements'] if item['role'] == 'option']
    matches = [item for item in options if design_name(item['label']) == 'PROBABILITYSHEATH']
    if not matches:
        return 'sealed-city-and-armour-availability'
    choice, = matches
    if not choice['name_matches_definition']:
        raise ProtocolError('Original Probability Sheath paint and native ID differ')
    oracle.click_center(driver, picker, choice['id'])
    changed = trace.measured(driver, 'workshop-armor-draft', lambda im: design_surface(driver, trace, im))
    if (changed['draft_armor']['id'] != choice['native_id'] or
            design_name(changed['draft_armor']['name']) != 'PROBABILITYSHEATH'):
        raise ProtocolError('Original Probability Sheath did not enter the native draft')
    key(driver, changed, 'Escape')
    dismissed = trace.ready_map(driver, 'workshop-returned-map', 3081)
    if dismissed['world_sha256'] != map_point['world_sha256']:
        raise ProtocolError('Original Workshop Escape changed the world or committed a prototype')
    return 'sealed-city-and-armour-draft'


def run_route(driver, trace, fixture):
    point = trace.ready_map(driver, 'MY3081', 3081, world_map=True)
    before = trace.show_oak(driver, point, 'oak-before', True)
    if (before['city']['native_slot'] != fixture['city']['native_slot'] or
            before['city']['project'] != -69 or 29 not in before['research'][0]['owned_tech_ids']):
        raise ProtocolError('Original Tachyon comparison lacks the expected city and original technology')
    oak, oak_options = catalogue(driver, trace, before, 'city')
    if oak['world_sha256'] != before['world_sha256']:
        raise ProtocolError('Original Oak Cancel changed the sampled world')
    key(driver, oak, 'Escape')
    point = trace.ready_map(driver, 'oak-to-map', 3081, world_map=True)
    before_capital = capital_city(driver, trace, point)
    capital, capital_options = catalogue(driver, trace, before_capital, 'capital')
    if capital['world_sha256'] != before_capital['world_sha256']:
        raise ProtocolError('Original capital Cancel changed the sampled world')
    key(driver, capital, 'Escape')
    point = trace.ready_map(driver, 'workshop-scope-start', 3081)
    if point['world_sha256'] != before['world_sha256']:
        raise ProtocolError('Original comparative city catalogue navigation changed the world')
    return armour_route(driver, trace, point)


def capture(args, fixture, folder):
    save, session, source = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = oracle.Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE980 runtime differs from its sealed source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE980 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE980 restored a different native world')
        end = run_route(driver, trace, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(CASES)
    if args.inputs.stat().st_mode & 0o077 or (not args.pilot and load_request() != probe_request(suite)):
        raise ProtocolError('Original TRACE980 Tachyon requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE980 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE980 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE980 Tachyon Field: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE980 Tachyon reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
