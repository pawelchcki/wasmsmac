#!/usr/bin/env python3
"""Read the original TRACE960 low Gaian reserves and installed facilities."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from inspect import getsource
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_facility_maintenance_original as maintenance
from state_trace import t950_grid_energy_original as energy
from state_trace import t960_market_load_original as original_load
from state_trace import t960_maintenance_contract as contract
from ui.vision import VisionError

original, prior, campaign = original_load.original, original_load.prior, original_load.campaign
orbital, rover, paint, city = original_load.orbital, original_load.rover, original_load.paint, original_load.city
market, grid = original_load.market, original_load.grid
MARKET_OBSERVATION = SOURCE.with_name('observations') / 'smacx-gog-2.0-t960-market-load.json'


def fingerprint():
    result = sha256(original_load.fingerprint().encode())
    dependencies = (original, energy, energy.resources, maintenance)
    for path in (SOURCE, contract.CASES, Path(contract.__file__), *(Path(m.__file__) for m in dependencies)):
        result.update(path.read_bytes())
    return result.hexdigest()


def maintenance_readback(driver, raw):
    cities = energy.read_energy(driver, raw, 7)
    bases = {'bases': [{'native_slot': base['runtime_id'], 'id': str(base['runtime_id'])} for base in raw['bases']]}
    snapshot = maintenance.read_maintenance_state(driver, bases)
    bits = snapshot['installed_facilities']
    if any([v for v in bits[str(city['native_slot'])] if v] != city['facilities'] for city in cities):
        raise VisionError('Original facility bit readers did not agree')
    return cities, snapshot['treasuries']


def facility_catalogue(driver, ids):
    with closing(original.NativeMemory(driver)) as memory:
        return [{'id': key, 'name': memory.text(memory.image_word(prior.opening.FACILITY_DEFINITIONS +
                                                                 maintenance.FACILITY_STRIDE * key)),
                 'nominal_maintenance': memory.image_word(prior.opening.FACILITY_DEFINITIONS +
                                                          maintenance.FACILITY_STRIDE * key + 16, signed=True)}
                for key in sorted(ids)]


def valid_specialists(memory, owner, population, specialists):
    if 0 <= specialists <= population:
        return True
    return owner == 2 and population < specialists <= 127 and 967 <= memory.image_word(0x009A64D4) <= 971


def late_native_reader():
    """Keep the frozen reader's other guards and expose the observed late raw counts."""
    code = getsource(original.native)
    changes = {'not 0<=specialists<=pop': 'not valid_specialists(m,owner,pop,specialists)',
               'workers=pop-specialists,': 'workers=pop-specialists if specialists<=pop else None,'}
    for old, new in changes.items():
        if code.count(old) != 1:
            raise ProtocolError('Original strict population reader changed unexpectedly')
        code = code.replace(old, new)
    scope = {**vars(original), 'valid_specialists': valid_specialists}
    exec(compile(code, '<read-only TRACE960 epidemic observer>', 'exec'), scope)
    return scope['native']


read_native = late_native_reader()


class LateCampaign(campaign.Campaign):
    def raw(self):
        return read_native(self.driver)


def notice_view(image, vision):
    try:
        return original_load.market_route.modal_view(image, vision)
    except VisionError:
        pass
    try:
        return riot_view(image, vision)
    except VisionError:
        pass
    try:
        return perihelion_view(image, vision)
    except VisionError:
        return epidemic_view(image, vision)


def perihelion_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (396, 255, 626, 282), paint.BLUE, 'CHIEF PLANETOLOGIST'),
             prior.glyph(image, vision, 'perihelion', (383, 289, 848, 311), paint.BLUE,
                         'HERCULES (ALPHA CENTAURI B) IS APPROACHING PERIHELION! FOR THE',
                         alternate='HERCULES (ALPHA CENTAURI B} IS APPROACHING PERIHELION! FOR THE'),
             prior.glyph(image, vision, 'duration', (383, 310, 848, 332), paint.BLUE,
                         'NEXT 20 YEARS, WE EXPECT NATIVE LIFE ACTIVITY TO INCREASE'),
             prior.glyph(image, vision, 'message', (383, 331, 848, 352), paint.BLUE, 'DRAMATICALLY.'),
             *city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439))]
    return items, {'notice_kind': 'hercules-perihelion', 'reported_years': 20}, [511, 432]


def riot_view(image, vision):
    body = grid.hab.hab.capital_notice(image, vision, 'PSYCH CHAPLAIN',
                                       'DRONE RIOTS AT CHILDREN OF EARTH! NON-ESSENTIAL BASE FUNCTIONS', 'SUSPENDED.')
    selected, = (element['id'] for element in body if element.get('selected'))
    return body, {'notice_kind': 'gaian-riots', 'notice_focus': selected}, [676, 482]


def epidemic_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (415, 259, 608, 280), paint.BLUE, 'OPERATIONS DIRECTOR'),
             prior.glyph(image, vision, 'epidemic-origin', (383, 289, 848, 311), paint.BLUE,
                         "PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT THE LEADER'S HORDE! ALL",
                         alternate="PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT THE LEADER'S HORDEL ALL"),
             prior.glyph(image, vision, 'reported-radius', (383, 310, 848, 332), paint.BLUE,
                         'BASES WITHIN 6 SQUARES OF THE LEADER’S HORDE AFFECTED, EXCEPT',
                         alternate="BASES WITHIN 6 SQUARES OF THE LEADER'S HORDE AFFECTED, EXCEPT"),
             prior.glyph(image, vision, 'medical-exception', (383, 331, 848, 352), paint.BLUE,
                         'THOSE WITH HOSPITALS OR OTHER ADVANCED MEDICAL FACILITIES! (RADIUS'),
             prior.glyph(image, vision, 'radius-description', (383, 351, 848, 373), paint.BLUE,
                         'OF EFFECT EQUALS HALF BASE’S POPULATION).',
                         alternate="OF EFFECT EQUALS HALF BASE'S POPULATION)."),
             *city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439))]
    return items, {'notice_kind': 'prometheus-epidemic', 'epidemic_origin': "The Leader's Horde", 'radius': 6}, [511, 432]


class Trace(original_load.Trace):
    def ready_map(self, driver, key, year, world_map=False):
        point = super().ready_map(driver, key, year, world_map=world_map)
        if year >= 3066:
            image = prior.screenshot(self.path / f'{key}.png', self)
            label = market.glyph(image, self.vision, (783, 740, 900, 756), {rover.hud.TEAL_TEXT})
            value = re.fullmatch(r'(?:ENERGY|ENEROY):\s*(-?\d+)', label['label'])
            if value is None:
                raise VisionError('Original low-reserve HUD is unreadable')
            point['painted_gaian_credits'] = int(value[1])
            point['locations']['elements'].append(paint.element('gaian-energy', 'text', label['label'],
                                                                 label['glyph_bounds'], 'glyph-pixels'))
        return point

    def record(self, driver, key, elements, details):
        controller = LateCampaign(driver, self, self.path, self.path)
        raw = controller.raw()
        rows, treasury = maintenance_readback(driver, raw)
        world = controller.world(raw)
        grid.aero.shared.validate_world(grid.aero.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        markets = market.market_slots(driver)
        headquarters = original_load.research.headquarters(driver, raw)
        credits = city.energy.balances(driver)
        camera = rover.map_camera.camera(driver)
        diplomacy = world['all_faction_diplomacy']
        sites, _ = grid.aero.route.census.city_roster(driver, raw)
        counts = {table: Counter(row['owner'] for row in raw[table]) for table in ('bases', 'units')}
        if (controller.raw() != raw or maintenance_readback(driver, raw) != (rows, treasury) or
                market.market_slots(driver) != markets or original_load.research.headquarters(driver, raw) != headquarters or
                city.energy.balances(driver) != credits or {name: row['credits'] for name, row in treasury.items()} != credits):
            raise VisionError('Original world, facility or maintenance state was sampled during a transition')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': diplomacy['modal'], 'camera': camera,
                 'selection': world['active_selection'], 'market_slots': markets, 'headquarters': headquarters,
                 'faction_credits': credits, 'research': original_load.research.research_rows(raw),
                 'diplomacy_context': {key: diplomacy[key] for key in ('modal', 'commlink', 'session', 'peer_slot')},
                 'faction_counts': {str(p['id']): {table: count[p['id']] for table, count in counts.items()}
                                    for p in raw['players']},
                 'world_sha256': grid.extract.world_hash(world),
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])}, 'locations': {'elements': elements},
                 'facility_maintenance': {name: row['facility_maintenance'] for name, row in treasury.items()},
                 'gaian_cities': [row for row in rows if row['owner_slot'] == 1], **details}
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
            extra, year = original_load.market_deadline(prior.screenshot(self.path / f'{key}.png', self), self,
                                                        active['deadline_turn'])
            elements.extend(extra)
            point['painted_deadline_year'] = year
        if point.get('notice_kind') == 'gaian-riots':
            capital, = (site for site in sites if site['name'] == 'Children of Earth' and site['owner_slot'] == 1)
            point['riot_city'] = capital
        if point.get('notice_kind') == 'prometheus-epidemic':
            origin, = (site for site in sites if site['name'] == point['epidemic_origin'] and site['owner_slot'] == 2)
            point['epidemic_city'] = origin
        if key.startswith('MY') and raw['turn'] >= 965:
            point['city_facilities'] = [{k: row[k] for k in ('native_slot', 'owner_slot', 'name', 'tile_xy', 'facilities')}
                                        for row in rows]
        if raw['turn'] >= 967:
            point['specialist_anomalies'] = [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'],
                                              'tile_xy': [row['x'], row['y']], 'population': row['population'],
                                              'specialists': row['specialists']}
                                             for row in raw['bases'] if row['workers'] is None]
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, 'all_city_sites': sites})
        campaign.write_json(self.path / f'{key}.facilities.private.json', {'city_energy': rows, 'treasuries': treasury})
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def advance_one(self, driver, point, target):
        if (point['modal'] != 0 or point['native_turn'] != target - 1 or
                point['selection'] != {'mode': 0, 'selected_native_slot': -1}):
            raise ProtocolError('Original low-reserve route is not on the expected idle map')
        orbital.pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = LateCampaign(driver, self, self.path, self.path)
        frame = self.path / f'advance-{target}-poll.png'
        deadline, pending, stable = time.monotonic() + 85, None, None
        seen = set()
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.28)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original low-reserve route advanced beyond the requested turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    items, details, ack = notice_view(prior.screenshot(frame, self), self)
                    identity = (details['notice_kind'], details.get('aisite'), details.get('ai_project'))
                    if identity in seen:
                        raise VisionError('Original notice already acknowledged')
                    key = f'notice-{target}-{len(seen) + 1}'
                    shutil.copyfile(frame, self.path / f'{key}.png')
                    notice = self.record(driver, key, items, {'toward_native_turn': target, **details})
                except VisionError:
                    if time.monotonic() - pending > 6:
                        key = f'unknown-pending-{target}'
                        shutil.copyfile(frame, self.path / f'{key}.png')
                        self.record(driver, key, [], {'toward_native_turn': target})
                        return None
                    time.sleep(.28)
                    continue
                if notice['modal'] != 1:
                    raise ProtocolError('Original recognized notice is no longer a live modal')
                seen.add(identity)
                self.events.append(key)
                if notice['notice_kind'] == 'gaian-riots':
                    if notice['notice_focus'] != 'zoom':
                        raise ProtocolError('Original Children of Earth riot lacks its observed default focus')
                    orbital.pointer(driver, notice, 'proceed', (510, 452))

                    def focused(image):
                        controls, focus, _ = riot_view(image, self)
                        if focus['notice_focus'] != 'proceed':
                            raise VisionError('Original riot Proceed is still focusing')
                        return controls, {'toward_native_turn': target, **focus}

                    notice = self.measured(driver, key + '-proceed', focused)
                orbital.pointer(driver, notice, 'ok', ack)
                time.sleep(.45)
                pending, stable = None, None
            elif raw['turn'] == target:
                if stable == raw:
                    return self.ready_map(driver, f'MY{2100 + target}', 2100 + target)
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original next turn did not settle')


def capture(args, fixture, folder):
    save, session, source, primary, _ = original_load.sources(args.inputs, fixture)
    if sha256(MARKET_OBSERVATION.read_bytes()).hexdigest() != fixture['market_reference_sha256']:
        raise ProtocolError('Frozen original market load prefix differs')
    reference, = read_json(MARKET_OBSERVATION)['observations']
    frozen = reference['output']['trace']
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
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
        if raw != source['native'] or point['market_slots'] != primary['saved']['market_slots']:
            raise ProtocolError('Original TRACE960 native or market Load differs from its source')
        comparisons = []
        for year in fixture['years'][1:]:
            point = trace.advance_one(driver, point, year - 2100)
            if point is None:
                break
            if year == 3065:
                for before, after in zip(frozen, trace.trace, strict=True):
                    shared = {key: after.get(key) for key in before}
                    comparisons.append({'id': before['id'], 'identical': shared == before})
                if not all(row['identical'] for row in comparisons):
                    raise ProtocolError('Original TRACE960 maintenance trace diverged inside its frozen 13-point prefix')
        prior.private_source(copied, fixture['save']['sha256'])
        ids = {identity for point in trace.trace for city in point['gaian_cities'] for identity in city['facilities']}
        definitions = facility_catalogue(driver, ids)
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'frozen_market_prefix': comparisons,
            'gaian_facility_definitions': definitions, 'end': 'settled' if point else 'unrelated-interruption'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    suite = read_json(contract.CASES)
    if args.inputs.stat().st_mode & 0o077 or load_request() != probe_request(suite):
        raise ProtocolError('Original TRACE960 maintenance replay requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE960 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE960 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE960 low-reserve replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE960 maintenance reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], market_reference_sha256=case['input']['market_reference_sha256'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
