#!/usr/bin/env python3
"""Measure the original TRACE720 city's stored intake through MY2826."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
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
from state_trace import children_of_earth_heat_wave_original as heat
from state_trace import children_of_earth_heat_wave_expiry_contract as contract
from state_trace import original_campaign_research as research
from ui.vision import VisionError

CASES = contract.CASES
deployment, original, prior = heat.deployment, heat.original, heat.prior
campaign, solar, rover, paint, city = heat.campaign, heat.solar, heat.rover, heat.paint, heat.city
shared = heat.contract.shared


def fingerprint():
    digest = sha256(heat.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__), Path(research.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {tip: read_json(private(folder / seal['name'], seal['sha256']))['files']
             for tip, seal in fixture['primary_seals'].items()}

    def sealed(tip, name, digest):
        if seals[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE720 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('720', source['name'], source['sha256'])
    receipt = read_json(sealed('720', 'save-720.private.json', source['receipt_sha256']))
    session = read_json(sealed('720', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 720 or receipt['year'] != 2821 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE720 save or session receipt differs')
    references = {}
    for phase, entries in fixture['phase_sources'].items():
        entry = {key: read_json(sealed(entries['seal'], info['name'], info['sha256']))
                 for key, info in entries.items() if key != 'seal'}
        if 'intakes' in entry and entry['intakes']['checkpoint_sha256'] != entries['world']['sha256']:
            raise ProtocolError('Original primary city intake is not bound to its native world')
        references[phase] = entry
    return save, session, references


def breakthrough(image, vision):
    return [prior.glyph(image, vision, 'headline', (314, 97, 711, 126), research.work.BLUE,
                        'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!'),
            prior.glyph(image, vision, 'technology', (273, 126, 751, 179), (173, 196, 192), 'APPLIED RELATIVITY'),
            *city.control(image, vision, 'ok', 'OK', (250, 648, 773, 670), (471, 651, 554, 666))]


def chooser(image, vision):
    data = research.chooser(image, vision.vision)
    caption = data['caption']
    elements = [paint.element('caption', 'text', caption['painted_label'], caption['bounds'], 'glyph-pixels')]
    for card in data['cards']:
        identity = f"card-{card['row']}-{card['column']}"
        title = card['title']
        label = title['painted_label']
        if identity == 'card-0-3':
            lines = title.get('lines', [])
            if (card['card_bounds'] != [606, 206, 785, 587] or len(lines) != 2 or
                    lines[0]['painted_label'] != 'ADV. ECOLOGICAL' or
                    lines[1]['painted_label'] not in ('ENGINEERING', 'FNNINEERINN', 'ENAINEERINA')):
                raise VisionError('Original Advanced Ecological Engineering card differs')
            label = 'ADV. ECOLOGICAL ENGINEERING'
        elements.extend((paint.element(identity, 'option', label, card['card_bounds'], 'painted-card-frame'),
                         paint.element(identity + '-title', 'text', label, title['bounds'], 'glyph-pixels', identity)))
    if not any(element['id'] == 'card-0-3' for element in elements):
        raise VisionError('Original chooser lacks its guarded Advanced Ecological Engineering card')
    return elements


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, references):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.references, self.points = references, []

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        flare, cities = solar.native_values(self.driver, raw)
        credits = city.energy.balances(self.driver)
        camera = rover.map_camera.camera(self.driver)
        with closing(original.NativeMemory(self.driver)) as memory:
            for name in ('children', 'oak'):
                expected = self.fixture[name]
                slot = expected['native_slot']
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                row, = (item for item in cities if item['native_slot'] == slot)
                if (memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET) != expected['name'] or
                        (row['owner_slot'], row['tile_xy']) != (expected['owner_slot'], expected['tile_xy'])):
                    raise ProtocolError('Original TRACE720 comparator city identity differs')
        if (self.controller.raw() != raw or solar.native_values(self.driver, raw) != (flare, cities) or
                city.energy.balances(self.driver) != credits):
            raise ProtocolError('Original TRACE720 native intake or treasury changes during readback')
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('bases', 'units')}
        gaian = raw['players'][0]
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'flare_word': flare,
                 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                               'city_count': counts['bases'][p['id']], 'unit_count': counts['units'][p['id']]}
                              for p in raw['players']],
                 'faction_credits': credits, 'city_intakes': cities,
                 'stored_energy_by_faction': heat.contract.solar.energy_totals(cities),
                 'gaian_research': {'owns_applied_relativity': 9 in gaian['owned_tech_ids'],
                                    'target_id': gaian['research_target'], 'accumulated': gaian['research_accumulated']},
                 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point}
        ref = self.references.get(identity)
        if ref is not None:
            base = ref['world'].get('state', ref['world'])
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(base), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(base['world_tiles'], world['world_tiles'])
            if 'intakes' in ref:
                data = ref['intakes']
                primary = {row['slot']: row for row in data['city_stored_intakes']}
                same_sites = len(primary) == len(cities) and all(
                    row['native_slot'] in primary and
                    (primary[row['native_slot']]['owner'], primary[row['native_slot']]['tile']) == (row['owner_slot'], row['tile_xy'])
                    for row in cities)
                point['uninterrupted_intake'] = {'flare_word': data['stored_flare_word'],
                    'same_city_sites': same_sites,
                    'different_city_slots': [row['native_slot'] for row in cities if row['native_slot'] in primary and
                                             any(value != row[key] for key, value in primary[row['native_slot']]['intake'].items())]}
                receipt['primary_city_intakes'] = data['city_stored_intakes']
        shutil.copyfile(frame, self.folder / (identity + '.png'))
        campaign.write_json(self.folder / (identity + '.private.json'), receipt)
        self.points.append(point)
        return point

    def map_point(self, identity, raw, frame):
        return self.record(identity, raw, frame, prior.map_hud(frame, self.vision, 2100 + raw['turn'])['elements'])

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original TRACE720 is awaiting a different unit input')
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        _, label = prior.map_hud(ready, vision, 2099 + target)['elements']
        click = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= click[0] < right and top <= click[1] < bottom):
            raise VisionError('Original TRACE720 Turn Complete point misses its freshly measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, previous, prompts = time.monotonic() + 55, None, 0
        while time.monotonic() < deadline:
            driver.snapshot(poll)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE720 advanced too far')
            if modal:
                previous = None
                if raw['turn'] == target == 726 and prompts < 2:
                    inspect, name, control, xy = (
                        (breakthrough, 'applied-relativity-notice', 'ok', (512, 658)),
                        (chooser, 'research-chooser', 'card-0-3', (696, 275)))[prompts]
                    try:
                        elements = inspect(prior.screenshot(poll, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record(name, raw, poll, elements)
                        if point['modal'] != 1:
                            raise ProtocolError('Original TRACE720 research paint no longer has a live modal')
                        city.click(driver, point, control, xy)
                        point['research_click'] = point.pop('input')
                        prompts += 1
            elif raw['turn'] == target:
                if prompts == 2 and previous is None:
                    try:
                        self.map_point('after-choice', raw, poll)
                    except VisionError:
                        time.sleep(.3)
                        continue
                if raw == previous:
                    self.map_point(f'MY{2100 + target}', raw, poll)
                    return
                previous = raw
            time.sleep(.3)
        flare, cities = solar.native_values(driver, self.controller.raw())
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json',
                            {'flare_word': flare, 'city_intakes': cities, 'world': self.controller.world(self.controller.raw())})
        raise ProtocolError('Original TRACE720 stopped at an unverified pending screen or unstable world')


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE720 replay runtime differs from its sealed original')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(p.is_file() and p.suffix.casefold() == '.sav' for p in saves.iterdir()):
            raise ProtocolError('Original TRACE720 private fixture already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE720 setup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = deployment.load(driver, vision, folder, save, fixture)
        trace = Trace(driver, vision, folder, saves, fixture, references)
        trace.map_point('loaded', raw, folder / 'reloaded-map.png')
        if raw != references['loaded']['world']['state']['native']:
            raise ProtocolError('Original TRACE720 loaded native world differs from the original Save prefix')
        for target in range(722, 727):
            trace.advance(target)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE720 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE720 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE720 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Children of Earth Heat Wave end boundary: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE720 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
