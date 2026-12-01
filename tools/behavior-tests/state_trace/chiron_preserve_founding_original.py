#!/usr/bin/env python3
"""Replay an original BR636 Colony Pod and observe Chiron Preserve's founding."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_rover_formers_original as rover, chiron_preserve_founding_contract as contract
from state_trace import map_zoom_original as map_paint
from ui import colony_found_menu_original as naming
from ui.vision import VisionError

original, prior, campaign, paint, shared = rover.original, rover.prior, rover.campaign, rover.paint, contract.shared
city = rover.city


def fingerprint():
    digest = sha256((rover.fingerprint() + naming.fingerprint() + map_paint.fingerprint()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    save, source, seal, pre = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'pre_input_seal'))
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'resettlement-636-save.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2737 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original BR636 source identity differs')
    saved = read_json(private(folder / seal['name'], seal['sha256']))
    before = read_json(private(folder / pre['name'], pre['sha256']))
    recorded = fixture['primary_records']['resettlement-636-save-confirmed.private.json']
    if (saved[save['name']], saved['resettlement-636-save.private.json'], saved['resettlement-636-save-confirmed.private.json'],
        before['campaign-my2737-pre-next-turn-modal.private.json']) != (save['sha256'], save['receipt_sha256'], recorded, recorded):
        raise ProtocolError('Original BR636 save seal differs')
    references = {name: read_json(private(folder / name, digest)) for name, digest in fixture['primary_records'].items()}
    return path, session, references


def load(driver, vision, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, frame, 45, 1)
    backdrop = prior.screenshot(frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, vision)
    stem = paint.text(image, (382, 231, 422, 246), paint.NAVY, vision.vision, compact=True)
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem != save.stem:
        raise VisionError('Original Load does not visibly select the sealed BR636.SAV')
    selected = [paint.element('selector', 'dialog', 'Load', paint.shell(image, backdrop, (327, 131, 703, 565)),
                              'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != 'MISSION YEAR 2737':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    loaded = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return loaded, {'fresh_native_turn': fresh['turn'], 'requested_year': 2737,
                    'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                    'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def naming_view(driver, image, vision, reader):
    if not reader.present(image):
        raise VisionError('Original Base Name dialog has not opened')
    values = reader.read(driver, image)
    if values != {'caption': 'ENTER A NAME FOR YOUR NEW BASE.', 'label': 'NAME:', 'value': 'CHIRON PRESERVE',
                  'buttons': ['OK', 'CANCEL']}:
        raise VisionError('Original base-name field or choices differ')
    selected_color = (100, 81, 63)
    items = [prior.glyph(image, vision, 'title', (264, 259, 755, 283), paint.BLUE, values['caption']),
             prior.glyph(image, vision, 'name-label', (270, 292, 322, 318), (120, 164, 212), values['label']),
             paint.element('edit', 'text-field', 'Name', paint.bounds(image, (266, 293, 754, 317), {selected_color}),
                           'painted-highlight', selected=True),
             prior.glyph(image, vision, 'name-value', (324, 295, 431, 313), paint.BLACK, values['value'], parent='edit')]
    items.extend(city.control(image, vision, 'ok', 'OK', (269, 333, 512, 358), (365, 336, 415, 353)))
    items.extend(city.control(image, vision, 'cancel', 'CANCEL', (512, 333, 755, 358), (594, 336, 674, 353)))
    return items, {'suggested_name': values['value']}


def founded_notice(image, vision):
    elements = [prior.glyph(image, vision, 'title', (418, 259, 609, 283), paint.BLUE, 'CHIEF LIBRARIAN'),
                prior.glyph(image, vision, 'notice', (380, 287, 841, 311), paint.BLUE,
                            'CHIRON PRESERVE FOUNDED IN 2737.')]
    elements.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440)))
    return elements, {}


def city_view(image, vision):
    elements = [prior.glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHIRON PRESERVE'),
                prior.glyph(image, vision, 'project-label', (10, 637, 136, 655), (53, 61, 115), 'RECON ROVER')]
    for name, y in (('change', 714), ('hurry', 736)):
        elements.extend(city.control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    return elements, {}


def map_view(image, vision, found):
    hud = rover.hud
    locations = [prior.glyph(image, vision, 'mission-year', (785, 725, 901, 741), hud.TEAL_TEXT, 'MISSION YEAR 2737'),
                 prior.glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), hud.ORANGE_TEXT, 'TURN COMPLETE')]
    if found:
        bounds = map_paint.name_glyph_bounds(image, vision.vision, contract.NAME)
        locations.append(paint.element('map-city-label', 'text', contract.NAME, bounds, 'glyph-pixels'))
    return locations, {}


class FoundingVision(rover.RoverVision):
    def __init__(self, path, fixture, menu):
        super().__init__(path, fixture, menu)
        self.pending_technology = False

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1]
        rover.production.read_home_bases(driver, units)
        stack = [{'native_slot': unit['runtime_id'], 'owner_slot': unit['owner'], 'design_id': unit['prototype_id'],
                  'name': unit['prototype_name'], 'home_base_slot': unit['home_base_id'], 'order': unit['order_code'],
                  'tile_xy': [unit['x'], unit['y']]} for unit in units]
        selected = next((unit for unit in stack if unit['native_slot'] == world['active_selection']['selected_native_slot']), None)
        bases = [row for row in raw['bases'] if row['owner'] == 1]
        city_state = None
        if bases:
            base, = bases
            slot = base['runtime_id']
            queue, = (row for row in world['queues'] if row['base_slot'] == slot)
            with closing(original.NativeMemory(driver)) as memory:
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
            city_state = {'native_slot': slot, 'owner_slot': base['owner'], 'tile_xy': [base['x'], base['y']],
                          'name': name, 'population': base['population'], 'workers': base['workers'],
                          'specialists': base['specialists'], 'worked_mask': base['worked_mask'],
                          'doctor_codes': base['doctor_codes'], 'project': queue['project'], 'waiting': queue['waiting'],
                          'minerals': queue['minerals'], 'nutrients': base['raw_nutrients']}
        camera = rover.map_camera.camera(driver)
        credits = city.energy.balances(driver)
        if controller.raw() != raw:
            raise ProtocolError('Original BR636 world changed during a checkpoint')
        factions = [{'native_slot': row['id'], 'alive': row['alive'], 'is_human': row['is_human']} for row in raw['players']]
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'selected': selected, 'city': city_state,
                 'gaian_units': stack, 'factions': factions, 'gaian_credits': credits['player:1'],
                 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'observation': point,
                                                                 'faction_credits': credits, 'gaian_units': units})
        self.trace.append(point)
        return point


def run_route(driver, vision):
    point = vision.measured(driver, 'loaded', lambda image: map_view(image, vision, False))
    selected = point['selected']
    if (selected is None or point['city'] is not None or point['selection']['mode'] != 1 or
            (selected['native_slot'], selected['design_id'], selected['tile_xy']) != (139, 0, contract.TILE)):
        raise ProtocolError('Original saved Colony Pod is not active on the expected tile')
    original.base.raw_key(driver, 'b')
    point['input'] = {'key': 'b', 'actor': selected['native_slot']}
    reader = naming.NamingVision(vision.vision)
    point = vision.measured(driver, 'naming', lambda image: naming_view(driver, image, vision, reader))
    city.click(driver, point, 'ok', (390, 344))
    point = vision.measured(driver, 'founded-notice', lambda image: founded_notice(image, vision))
    city.click(driver, point, 'ok', (511, 432))
    point = vision.measured(driver, 'city-open', lambda image: city_view(image, vision))
    original.base.raw_key(driver, 'Escape')
    point['input'] = {'key': 'Escape'}
    vision.measured(driver, 'map-return', lambda image: map_view(image, vision, True))


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = FoundingVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original BR636 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original BR636 game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original BR636 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != references['resettlement-636-save-confirmed.private.json']['native']:
            raise ProtocolError('Original BR636 reloaded a different source world')
        run_route(driver, vision)
        comparisons = {}
        for phase, key in (('loaded', 'resettlement-636-save-confirmed'),
                           ('founded-notice', 'campaign-my2737-resettlement-chiron-preserve-founded'),
                           ('map-return', 'campaign-my2737-resettlement-map-return')):
            reference = references[key + '.private.json']
            observed = read_json(folder / f'{phase}.private.json')['state']
            comparisons[phase] = {'comparison': shared.comparison(shared.comparable_world(reference), shared.comparable_world(observed)),
                                  'changed_tiles': shared.changed_tiles(reference['world_tiles'], observed['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', comparisons)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                  'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original BR636 replay requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original BR636 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original BR636 artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original BR636 founding: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original BR636 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
