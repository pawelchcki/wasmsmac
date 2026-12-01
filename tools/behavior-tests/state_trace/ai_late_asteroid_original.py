#!/usr/bin/env python3
"""Replay an original asteroid strike, dust duration and native impact observations."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_rover_formers_original as rover
from state_trace import ai_late_solar_flares_original as flares, ai_late_asteroid_contract as contract
from ui.vision import VisionError

original, prior, campaign, paint, shared = rover.original, rover.prior, rover.campaign, rover.paint, contract.shared


def fingerprint():
    digest = sha256(flares.fingerprint().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    save, source, seal = (fixture[key] for key in ('save', 'campaign', 'primary_seal'))
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-580.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2681 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late asteroid source identity differs')
    manifest = read_json(private(folder / seal['name'], seal['sha256']))
    initial = {save['name']: save['sha256'], 'save-580.private.json': save['receipt_sha256'],
               'session.private.json': source['session_sha256'], 'my2681.private.json': fixture['primary_world_sha256']['2681']}
    if any(manifest['files'][name]['sha256'] != digest for name, digest in initial.items()):
        raise ProtocolError('Original late asteroid starting seal differs')
    for name, digest in fixture['primary_modal_receipts'].items():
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
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem not in ('TRACE580', 'TRACES80'):
        raise VisionError('Original Load does not visibly select the sealed TRACE580.SAV')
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
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != 'MISSION YEAR 2681':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    loaded = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return loaded, {'fresh_native_turn': fresh['turn'], 'requested_year': 2681,
                    'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                    'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


DUST_CLOUD_WORD = 0x009A680C
CITY_INTAKE = 176


def native_values(driver, raw):
    with closing(original.NativeMemory(driver)) as memory:
        values = []
        for city in raw['bases']:
            slot = city['runtime_id']
            address = memory.address(rover.production.BASE_TABLE + rover.production.BASE_STRIDE * slot)
            nutrients, minerals, energy = struct.unpack('<iii', memory.read(address + CITY_INTAKE, 12))
            values.append({'native_slot': slot, 'owner_slot': city['owner'], 'tile_xy': [city['x'], city['y']],
                           'nutrients': nutrients, 'minerals': minerals, 'energy': energy})
        return memory.image_word(DUST_CLOUD_WORD, signed=True), values


def announcement(image, vision):
    elements = [prior.glyph(image, vision, 'title', (388, 259, 641, 283), paint.BLUE, 'CHIEF PLANETOLOGIST'),
                prior.glyph(image, vision, 'report-1', (386, 288, 839, 311), paint.BLUE,
                            'MAJOR ASTEROID STRIKE NEAR UNIVERSITY BASE! MASSIVE CASUALTIES!',
                            alternate='MAJOR ASTEROID STRIKE NEAR UNIVERSITY BASEL MASSIVE CASUALTIES!'),
                prior.glyph(image, vision, 'report-2', (386, 311, 826, 332), paint.BLUE,
                            'DUST CLOUDS WILL REDUCE GLOBAL ENERGY PRODUCTION FOR NEXT TEN'),
                prior.glyph(image, vision, 'report-3', (386, 332, 445, 350), paint.BLUE, 'YEARS.')]
    elements.extend(rover.city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440)))
    return elements


class AsteroidVision(rover.RoverVision):
    def __init__(self, path, fixture, menu):
        super().__init__(path, fixture, menu)
        self.pending_technology = False
        self.previous_tiles = None

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        dust, cities = native_values(driver, raw)
        credits = rover.city.energy.balances(driver)
        if controller.raw() != raw or native_values(driver, raw) != (dust, cities) or rover.city.energy.balances(driver) != credits:
            raise ProtocolError('Original asteroid world changed during a checkpoint')
        grid = world['world_tiles']
        delta = shared.changed_tiles(self.previous_tiles, grid) if self.previous_tiles is not None else []
        self.previous_tiles = grid
        actors = [{'native_slot': unit['runtime_id'], 'owner_slot': unit['owner'],
                   'tile_xy': [unit['x'], unit['y']], 'design_id': unit['prototype_id']}
                  for unit in raw['units']]
        factions = [{'native_slot': player['id'], 'alive': player['alive'], 'is_human': player['is_human']}
                    for player in raw['players']]
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'dust_word': dust, 'city_intakes': cities, 'units': actors, 'factions': factions,
                 'faction_credits': credits, 'terrain_changes': delta, 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'observation': point})
        self.trace.append(point)
        print(f"Observed original {key}: native {raw['turn']}, dust={dust}, {len(cities)} cities", file=sys.stderr, flush=True)
        return point

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            labels = announcement(rgb, self)
        except VisionError:
            return super().close_known_prompt(driver, image)
        raw = original.native(driver)
        key = f"asteroid-announcement-MY{2100 + raw['turn']}"
        if any(point['id'] == key for point in self.trace):
            raise ProtocolError('Original asteroid announcement remained open after its measured OK')
        rgb.save(self.path / f'{key}.png')
        point = self.record(driver, key, labels, {})
        rover.city.click(driver, point, 'ok', (511, 432))
        return True


def run_route(driver, vision, controller):
    vision.map(driver, 'loaded', 2681)
    for year in vision.fixture['years'][1:]:
        prior.advance(driver, vision, vision.path, controller, year)
        vision.map(driver, f'MY{year}', year)


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = AsteroidVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late asteroid runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original late asteroid game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original late asteroid map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != references[2681]['native']:
            raise ProtocolError('Original late asteroid reloaded a different native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        run_route(driver, vision, controller)
        comparisons = {}
        for year, reference in references.items():
            phase = 'loaded' if year == 2681 else f'MY{year}'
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
        raise ProtocolError('Original late asteroid requires its declared owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Solar Collector replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late asteroid artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original asteroid trace: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original asteroid observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(contract.stable_projection(output), case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
