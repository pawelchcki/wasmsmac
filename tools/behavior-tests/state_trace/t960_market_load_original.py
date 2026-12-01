#!/usr/bin/env python3
"""Observe whether original TRACE960 reload restores the Hive energy market fields."""

import argparse
from collections import Counter
from contextlib import ExitStack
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
from state_trace import ai_hive_late_research_replay_original as research
from state_trace import t950_allocation_market_original as market_route
from state_trace import t960_market_load_contract as contract
from ui.vision import VisionError

original, prior, campaign = market_route.original, market_route.prior, market_route.campaign
orbital, city, rover = market_route.orbital, market_route.city, market_route.rover
grid, market, paint = market_route.grid, market_route.market, market_route.paint


def fingerprint():
    result = sha256((market_route.fingerprint() + research.fingerprint()).encode())
    for path in (SOURCE, contract.CASES, Path(contract.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def sources(folder, fixture):
    pin = fixture['source_seal']
    manifest = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def sealed(name, digest):
        if manifest[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE960 input does not match the owner seal')
        return prior.private_source(folder / name, digest)

    pin, settings = (fixture[key] for key in ('save', 'campaign'))
    save = sealed(pin['name'], pin['sha256'])
    receipt = read_json(sealed('save-960.private.json', pin['receipt_sha256']))
    session = read_json(sealed('session.private.json', settings['session_sha256']))
    world_pin = fixture['source_world']
    world = read_json(sealed(world_pin['name'], world_pin['sha256']))['state']
    if (save.stat().st_size != pin['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != pin[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [960, 3061] or
            any(session[k] != settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            world['native']['turn'] != pin['native_turn'] or
            (len(world['native']['bases']), len(world['native']['units'])) != (40, 428)):
        raise ProtocolError('Original TRACE960 save identity or starting world differs')
    primary, pending_frame = {}, None
    for phase, moment in (('pending', 960), ('saved', 961)):
        pins = fixture['witnesses'][phase]
        witnesses = {k: sealed(row['name'], row['sha256']) for k, row in pins.items()}
        readback = read_json(witnesses['market'])
        phase_world = read_json(witnesses['world'])
        if (readback['checkpoint_sha256'] != pins['world']['sha256'] or readback['frame_sha256'] != pins['frame']['sha256'] or
                readback['native_turn'] != moment or phase_world['native']['turn'] != moment or
                readback['session_sha256'] != settings['session_sha256'] or
                readback['original_executable_sha256'] != session['executable_sha256'] or
                (phase == 'saved' and phase_world != world)):
            raise ProtocolError('Original independent market witness differs from its sealed world')
        if phase == 'pending':
            pending_frame = witnesses['frame']
        primary[phase] = {'native_turn': moment, 'market_slots': readback['faction_market_native_fields'],
                          'faction_credits': readback['faction_energy'], 'context': readback['actual_diplomacy_context'],
                          'headquarters': [{'native_slot': h['native_base_slot'], 'owner_slot': h['owner'],
                                            'name': h['name'], 'tile_xy': h['tile']}
                                           for h in readback['original_installed_headquarters']],
                          'research': research.research_rows(phase_world['native'])}
    return save, session, world, primary, pending_frame


def market_deadline(image, vision, deadline):
    body = prior.glyph(image, vision, 'market-hq-reference', (383, 309, 849, 332), paint.BLUE,
                       'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS')
    box = (383, 330, 849, 351)
    observed = paint.text(image, box, paint.BLUE, vision.vision)
    match = re.match(r'BEFORE M\.[Y¥]\. (\d{4}),', observed)
    if match is None or int(match[1]) != 2100 + deadline:
        raise VisionError('Original market notice’s painted deadline does not match the live native turn')
    label = paint.element('market-deadline', 'text', f'Mission Year {match[1]}',
                          paint.bounds(image, box, {paint.BLUE}), 'glyph-pixels')
    return [body, label], int(match[1])


def excluding_peer(world):
    diplomacy = {key: value for key, value in world['all_faction_diplomacy'].items() if key != 'peer_slot'}
    return {**world, 'all_faction_diplomacy': diplomacy}


class Trace(orbital.Trace):
    advance_one = market_route.Trace.advance_one

    def __init__(self, path, fixture, reader):
        super().__init__(path, fixture, {}, {}, reader)
        self.events = []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        grid.aero.shared.validate_world(grid.aero.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        markets = market.market_slots(driver)
        headquarters = research.headquarters(driver, raw)
        credits = city.energy.balances(driver)
        camera = rover.map_camera.camera(driver)
        diplomacy = prior.diplomacy.native_diplomacy(driver)
        sites, _ = grid.aero.route.census.city_roster(driver, raw)
        counts = {table: Counter(row['owner'] for row in raw[table]) for table in ('bases', 'units')}
        if (controller.raw() != raw or market.market_slots(driver) != markets or
                research.headquarters(driver, raw) != headquarters or city.energy.balances(driver) != credits):
            raise VisionError('Original market readback was sampled during a transition')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': diplomacy['modal'], 'camera': camera,
                 'selection': world['active_selection'], 'market_slots': markets, 'headquarters': headquarters,
                 'faction_credits': credits, 'research': research.research_rows(raw),
                 'diplomacy_context': {key: diplomacy[key] for key in ('modal', 'commlink', 'session', 'peer_slot')},
                 'faction_counts': {str(p['id']): {table: count[p['id']] for table, count in counts.items()}
                                    for p in raw['players']},
                 'world_sha256': grid.extract.world_hash(world),
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])}, 'locations': {'elements': elements},
                 **details}
        if 'aisite' in point:
            matching = [site for site in sites if site['owner_slot'] == 2 and site['name'].upper() == point['aisite']]
            if len(matching) != 1:
                raise VisionError('Original notice does not bind to one actual Hive city')
            point['notice_city'], = matching
            point['notice_queue'], = (queue for queue in world['queues'] if queue['tile'] == matching[0]['tile_xy'])
        if point.get('notice_kind') == 'hive-energy-market':
            active = markets['player:2']
            if active['stake'] <= 0 or active['deadline_turn'] <= raw['turn'] or diplomacy['peer_slot'] != 2:
                raise ProtocolError('Original Hive market notice has no corresponding native Hive entry')
            extra, year = market_deadline(prior.screenshot(self.path / f'{key}.png', self), self,
                                          active['deadline_turn'])
            elements.extend(extra)
            point['painted_deadline_year'] = year
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, 'all_city_sites': sites})
        self.trace.append(point)
        self.worlds.append(world)
        return point


def capture(args, fixture, folder):
    save, session, source, primary, pending_frame = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        image = prior.screenshot(pending_frame, trace)
        items, details, _ = market_route.modal_view(image, trace)
        if details['notice_kind'] != 'hive-energy-market':
            raise ProtocolError('Sealed original pending frame does not show the Hive market notice')
        more, year = market_deadline(image, trace, primary['pending']['market_slots']['player:2']['deadline_turn'])
        primary['pending']['painted_deadline_year'] = year
        primary['pending']['locations'] = {'elements': [*items, *more]}
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE960 runtime differs from its sealed source')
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
            raise ProtocolError('Original TRACE960 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        point = trace.ready_map(driver, 'MY3061', 3061)
        comparison = {'same_native_load': raw == source['native'],
                      'same_full_world': trace.worlds[-1] == source,
                      'same_full_world_except_peer_slot': excluding_peer(trace.worlds[-1]) == excluding_peer(source),
                      'saved_peer_slot': source['all_faction_diplomacy']['peer_slot'],
                      'reloaded_peer_slot': point['diplomacy_context']['peer_slot'],
                      'same_market_slots': point['market_slots'] == primary['saved']['market_slots'],
                      'same_headquarters': point['headquarters'] == primary['saved']['headquarters'],
                      'same_faction_credits': point['faction_credits'] == primary['saved']['faction_credits']}
        for year in fixture['years'][1:]:
            point = trace.advance_one(driver, point, year - 2100)
            if point is None:
                break
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'uninterrupted': primary, 'load_comparison': comparison,
            'end': 'settled' if point else 'unrelated-interruption'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    suite = read_json(contract.CASES)
    if args.inputs.stat().st_mode & 0o077 or load_request() != probe_request(suite):
        raise ProtocolError('Original TRACE960 replay requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE960 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE960 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE960 market persistence replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE960 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'],
                    uninterrupted=case['input']['witnesses'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
