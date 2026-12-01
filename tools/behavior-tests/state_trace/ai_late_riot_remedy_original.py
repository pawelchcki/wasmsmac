#!/usr/bin/env python3
"""Replay an original Doctor assignment and observe four ordinary later turns."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_hab_complex_original as hab, ai_late_riot_remedy_contract as contract
from ui.vision import VisionError

original, prior, campaign, paint, shared = hab.original, hab.prior, hab.campaign, hab.paint, contract.shared
rover, city = hab.rover, hab.city


def fingerprint():
    digest = sha256(hab.fingerprint().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, contract.PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    previous, = read_json(hab.contract.CASES)['cases']
    save, session, starting_worlds = hab.sources(folder, previous['input'])
    if any(fixture[key] != previous['input'][key] for key in ('save', 'campaign', 'primary_seal')):
        raise ProtocolError('Original Doctor source differs from the accepted T630 replay')
    if sha256(contract.PREFIX.read_bytes()).hexdigest() != fixture['prior_observation_sha256']:
        raise ProtocolError('Original Doctor source prefix fingerprint differs')
    expected = validate_observations(read_json(contract.PREFIX), read_json(hab.contract.CASES))[previous['id']]
    for name, digest in fixture['primary_modal_receipts'].items():
        prior.private_source(folder / name, digest)
    worlds = {int(year): read_json(prior.private_source(folder / f'my{year}.private.json', digest))['state']
              for year, digest in fixture['primary_world_sha256'].items()}
    return save, session, starting_worlds[2731], expected, worlds


def chooser(image, vision, focused):
    elements = [prior.glyph(image, vision, 'title', (380, 300, 640, 328), paint.BLUE,
                            'SELECT A JOB FOR THIS CITIZEN', alternate='SELECT & JOB FOR THIS CITIZEN')]
    specs = (('worker', 'WORKER', 339, (214, 343, 294, 358), None),
             ('technician', 'TECHNICIAN', 361, (214, 363, 300, 379), None),
             ('doctor', 'DOCTOR', 383, (214, 383, 300, 399), None),
             ('librarian', 'LIBRARIAN', 405, (214, 403, 302, 419), 'LIHRARIAN'))
    for identity, caption, y, glyph_box, alternate in specs:
        selected = image.getpixel((772, y + 6)) in paint.SELECTED_FILL
        if selected != (identity == focused):
            raise VisionError('Original citizen chooser focus has not settled')
        elements.append(paint.element(identity, 'option', caption,
                                      paint.bounds(image, (209, y, 811, y + 21), paint.spatial.CONTROL_FILL),
                                      'painted-control', selected=selected))
        elements.append(prior.glyph(image, vision, f'{identity}-label', glyph_box, paint.BLACK, caption,
                                    alternate=alternate, parent=identity))
    elements.append(prior.glyph(image, vision, 'doctor-effect', (705, 383, 807, 399), paint.BLACK, '+2 PSYCH',
                                parent='doctor'))
    elements.extend(city.control(image, vision, 'ok', 'OK', (212, 438, 510, 464), (323, 441, 395, 461)))
    elements.extend(city.control(image, vision, 'cancel', 'CANCEL', (511, 438, 813, 464), (623, 442, 735, 460)))
    return elements, {}


class RemedyVision(hab.HabVision):
    def __init__(self, path, fixture, menu):
        super().__init__(path, fixture, menu)
        self.follow_on = False
        self.final_turn = False

    def close_known_prompt(self, driver, image):
        if self.final_turn:
            rgb = image.convert('RGB')
            frame = self.path / f"last-turn-frame-{sha256(rgb.tobytes()).hexdigest()}.png"
            if not frame.exists():
                rgb.save(frame)
        return super().close_known_prompt(driver, image)

    def record(self, driver, key, elements, details):
        if not self.follow_on:
            return super().record(driver, key, elements, details)
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        capitals = [base for base in raw['bases'] if base['owner'] == 1]
        credits = city.energy.balances(driver)
        with closing(original.NativeMemory(driver)) as memory:
            facilities = {}
            for base in capitals:
                slot = base['runtime_id']
                addr = memory.address(city.facility.production.BASE_TABLE + slot * city.facility.production.BASE_STRIDE)
                bits = memory.read(addr + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
                facilities[slot] = [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]
        if controller.raw() != raw:
            raise ProtocolError('Original Doctor world changed during a checkpoint')
        gaian = Counter((unit['prototype_id'], unit['x'], unit['y']) for unit in raw['units'] if unit['owner'] == 1)
        watched = Counter((unit['owner'], unit['prototype_id']) for unit in raw['units']
                          if [unit['x'], unit['y']] == contract.WATCHED_TILE)
        factions = [{'native_slot': row['id'], 'alive': row['alive'], 'is_human': row['is_human']} for row in raw['players']]
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'factions': factions, 'gaian_credits': credits['player:1'],
                 'gaian_cities': [{'tile_xy': [base['x'], base['y']], 'native_slot': base['runtime_id'], 'owner_slot': 1,
                                   'population': base['population'], 'workers': base['workers'], 'specialists': base['specialists'],
                                   'worked_mask': base['worked_mask'], 'doctor_codes': base['doctor_codes'],
                                   'current_project': base['project_id'], 'minerals': base['raw_minerals'],
                                   'nutrients': base['raw_nutrients'], 'facilities': facilities[base['runtime_id']]}
                                  for base in capitals],
                 'gaian_units': [{'owner_slot': 1, 'design_id': kind, 'tile_xy': [x, y], 'count': count}
                                 for (kind, x, y), count in sorted(gaian.items())],
                 'watched_tile': {'tile_xy': contract.WATCHED_TILE,
                                  'unit_counts': [{'owner_slot': owner, 'design_id': kind, 'count': count}
                                                  for (owner, kind), count in sorted(watched.items())]},
                 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'observation': point,
                                                                 'faction_credits': credits})
        self.trace.append(point)
        print(f"Observed original {key}: {raw['turn']}, Gaian cities={len(capitals)}, tracked stack={len(watched)}",
              file=sys.stderr, flush=True)
        return point


def map_view(image, vision, driver, year):
    hud = rover.hud
    items = [prior.glyph(image, vision, 'mission-year', (785, 725, 901, 741), hud.TEAL_TEXT, f'MISSION YEAR {year}'),
             prior.glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), hud.ORANGE_TEXT, 'TURN COMPLETE')]
    if year == 2734:
        items.append(prior.glyph(image, vision, 'riot-ended', (290, 585, 557, 603), hud.TEAL_TEXT,
                                 "THE DRONE RIOTS AT GAIA'S LANDING HAVE ENDED.",
                                 alternate="THE DRONE RIOTS AT GAIA’S LANDING HAVE ENDED."))
    return items, {'camera': rover.map_camera.camera(driver)}


def run_route(driver, vision, controller, frozen):
    hab.run_route(driver, vision, controller)
    if vision.trace != frozen['trace']:
        raise ProtocolError('Original Doctor prefix differs from the accepted Hab Complex replay')
    vision.follow_on = True
    vision.trace = []
    point = vision.measured(driver, 'before-worker', lambda image: hab.city_view(image, vision, 'grown'))
    driver.click(289, 652)
    point['input'] = {'click_viewport_point': [289, 652]}
    point = vision.measured(driver, 'jobs', lambda image: chooser(image, vision, 'worker'))
    city.click(driver, point, 'doctor', (260, 392))
    point = vision.measured(driver, 'doctor-selected', lambda image: chooser(image, vision, 'doctor'))
    city.click(driver, point, 'ok', (360, 449))
    vision.measured(driver, 'doctor-confirmed', lambda image: hab.city_view(image, vision, 'grown'))
    original.base.raw_key(driver, 'Escape')
    vision.measured(driver, 'doctor-return-map', lambda image: map_view(image, vision, driver, 2733))
    for year in (2734, 2735, 2736, 2737):
        vision.final_turn = year == 2737
        prior.advance(driver, vision, vision.path, controller, year)
        vision.final_turn = False
        vision.measured(driver, f'MY{year}', lambda image: map_view(image, vision, driver, year))


def capture(args, fixture, folder):
    save, session, baseline, frozen, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = RemedyVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original Doctor runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Doctor game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original Doctor initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = hab.load(driver, vision, folder, save, fixture)
        if raw != baseline['native'] or loaded != frozen['load']:
            raise ProtocolError('Original Doctor reloaded a different source world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        run_route(driver, vision, controller, frozen)
        comparisons = {}
        for year, reference in references.items():
            phase = 'doctor-return-map' if year == 2733 else f'MY{year}'
            observed = read_json(folder / f'{phase}.private.json')['state']
            comparisons[phase] = {'comparison': shared.comparison(shared.comparable_world(reference), shared.comparable_world(observed)),
                                  'changed_tiles': shared.changed_tiles(reference['world_tiles'], observed['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', comparisons)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                  'prefix': {'checkpoint_count': len(hab.contract.STAGES), 'sha256': fixture['prior_observation_sha256']},
                  'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original Doctor replay requires its declared owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Doctor replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Doctor artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Doctor remedy: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original Doctor observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
