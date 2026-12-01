#!/usr/bin/env python3
"""Replay an original Rover Formers Solar Collector order and completion."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_rover_formers_original as rover
from state_trace import ai_late_rover_solar_contract as contract
from ui.vision import VisionError

original, prior, campaign, paint, shared = rover.original, rover.prior, rover.campaign, rover.paint, contract.shared


def fingerprint():
    digest = sha256(rover.fingerprint().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    save, source, seal = (fixture[key] for key in ('save', 'campaign', 'primary_seal'))
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-540.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2641 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late solar construction source identity differs')
    route = read_json(private(folder / seal['name'], seal['sha256']))
    if route['sources_saves']['540']['save']['sha256'] != save['sha256']:
        raise ProtocolError('Original late solar construction sealed route differs')
    sealed_receipts = {item['source']: item['sha256'] for item in route['additional_observed_stages']}
    for name, digest in fixture['primary_modal_receipts'].items():
        if sealed_receipts.get(name) != digest:
            raise ProtocolError('Original late solar construction auxiliary receipt differs')
        private(folder / name, digest)
    worlds = {year: read_json(private(folder / f'my{year}.private.json',
                                    fixture['primary_world_sha256'][str(year)]))['state'] for year in fixture['years']}
    return path, session, worlds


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
    stem = paint.text(image, (383, 232, 444, 245), paint.NAVY, vision.vision, compact=True)
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem not in ('TRACE540', 'TRACES40'):
        raise VisionError('Original Load does not visibly select the sealed TRACE540.SAV')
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
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != 'MISSION YEAR 2641':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    loaded = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return loaded, {'fresh_native_turn': fresh['turn'], 'requested_year': 2641,
                    'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                    'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


class SolarVision(rover.RoverVision):
    def __init__(self, path, fixture, menu):
        super().__init__(path, fixture, menu)
        self.pending_technology = False

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1 and unit['prototype_id'] == 67]
        if len(units) != 1:
            raise ProtocolError('Original replay needs exactly one Gaian Rover Formers')
        rover.production.read_home_bases(driver, units)
        unit, = units
        selected = world['active_selection'] == {'mode': 1, 'selected_native_slot': unit['runtime_id']}
        former = {'native_slot': unit['runtime_id'], 'design_id': 67, 'owner_slot': 1,
                  'home_base_slot': unit['home_base_id'], 'tile_xy': [unit['x'], unit['y']],
                  'order': unit['order_code'], 'work': unit['work'], 'movement_spent': unit['movement_spent'],
                  'damage': unit['damage'], 'active_selection': selected}
        tile, = (row for row in world['world_tiles']['tiles'] if row[1:3] == contract.TARGET)
        items = tile[world['world_tiles']['tile_columns'].index('items')]
        credits = rover.city.energy.balances(driver)
        if controller.raw() != raw:
            raise ProtocolError('Original Solar Collector world changed during a checkpoint')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'former': former, 'target_tile': {'tile_xy': tile[1:3], 'items': items},
                 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'faction_credits': credits,
                                                                'tracked_rover': unit, 'observation': point})
        self.trace.append(point)
        return point


def terraform_view(image, reader):
    items, extra = rover.menu_view(image, reader, True)
    command, = (item for item in items if item['id'] == 'terrain-2')
    if command['label'] != 'CONSTRUCT SOLAR COLLECTOR (4 TURNS)' or not command['enabled']:
        raise VisionError('Original Solar Collector action is not visibly available')
    return items, extra


def run_route(driver, vision, controller):
    point = vision.map(driver, 'loaded', 2641)
    selection = vision.fixture['selection']
    if (point['former']['tile_xy'] != contract.START or point['former']['active_selection'] or
            point['camera']['target_tile_xy'] != selection['loaded_camera_tile_xy']):
        raise ProtocolError('Original loaded Rover Formers or camera is not at the expected source tile')
    xy = selection['click_viewport_point']
    driver.click(*xy)
    point['input'] = {'click_viewport_point': xy}

    time.sleep(.45)
    point = vision.map(driver, 'selected', 2641)
    if not point['former']['active_selection'] or point['former']['tile_xy'] != contract.START:
        raise ProtocolError('Original pointer did not select the unique Rover Formers')
    original.base.raw_key(driver, 'KP_Right')
    point['key'] = 'KP_Right'

    time.sleep(.45)
    point = vision.map(driver, 'moved-east', 2641)
    if not point['former']['active_selection'] or point['former']['tile_xy'] != contract.TARGET:
        raise ProtocolError('Original Rover Formers did not reach the east tile')
    rover.city.click(driver, point, 'menu', (60, 539))
    point = vision.measured(driver, 'root-menu', lambda image: rover.menu_view(image, vision.menu, False))
    rover.city.click(driver, point, 'terraform', (27, 445))
    point = vision.measured(driver, 'terraform-menu', lambda image: terraform_view(image, vision.menu))
    if point['target_tile']['items'] & contract.SOLAR_MASK:
        raise ProtocolError('Original target already has a Solar Collector')
    rover.city.click(driver, point, 'terrain-2', (230, 51))

    deadline = time.monotonic() + 10
    while prior.diplomacy.native_diplomacy(driver)['modal'] and time.monotonic() < deadline:
        time.sleep(.2)
    point = vision.map(driver, 'issued', 2641)
    if point['former']['order'] != 7:
        raise ProtocolError('Original Solar Collector command did not leave its native construction order')
    for year in (2642, 2643, 2644):
        prior.advance(driver, vision, vision.path, controller, year)
        vision.map(driver, f'MY{year}', year)


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = SolarVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late solar construction runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original late solar construction game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original late solar construction map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != references[2641]['native']:
            raise ProtocolError('Original late solar construction reloaded a different native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        run_route(driver, vision, controller)
        comparisons = {}
        for year, reference in references.items():
            phase = 'loaded' if year == 2641 else f'MY{year}'
            observed = read_json(folder / f'{phase}.private.json')['state']
            comparisons[phase] = {'comparison': shared.comparison(shared.comparable_world(reference), shared.comparable_world(observed)),
                                  'changed_tiles': shared.changed_tiles(reference['world_tiles'], observed['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', comparisons)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original late solar construction requires its declared owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Solar Collector replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late solar construction artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Solar Collector trace: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original Solar Collector observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
