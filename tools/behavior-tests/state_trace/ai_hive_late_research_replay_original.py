#!/usr/bin/env python3
"""Measure a fresh original TRACE750 campaign's research and locations."""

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
from state_trace import ai_hive_late_research_replay_contract as contract
from state_trace import ai_hive_supercollider_replay_original as previous
from state_trace import original_campaign_research as research
from ui.vision import VisionError

CASES = contract.CASES
original, prior, deployment = previous.original, previous.prior, previous.deployment
campaign, rover, paint, city, shared = previous.campaign, previous.rover, previous.paint, previous.city, previous.shared


def fingerprint():
    digest = sha256(previous.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__), Path(research.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {tip: read_json(private(folder / row['name'], row['sha256']))['files']
             for tip, row in fixture['primary_seals'].items()}

    def sealed(tip, name, digest):
        if seals[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE750 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('750', source['name'], source['sha256'])
    receipt = read_json(sealed('750', 'save-750.private.json', source['receipt_sha256']))
    session = read_json(sealed('750', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 750 or receipt['year'] != 2851 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE750 save or session receipt differs')
    worlds = {key: read_json(sealed('760', row['name'], row['sha256']))
              for key, row in fixture['world_sources'].items()}
    projects = {key: read_json(sealed('760', row['name'], row['sha256']))
                for key, row in fixture['direct_projects'].items()}
    if any(row['checkpoint_sha256'] != fixture['world_sources'][key]['sha256'] for key, row in projects.items()):
        raise ProtocolError('Original TRACE750 project assignment is not bound to the compared world')
    return save, session, worlds, projects


def breakthrough(image, vision):
    return [prior.glyph(image, vision, 'headline', (314, 97, 711, 126), research.work.BLUE,
                        'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!'),
            prior.glyph(image, vision, 'technology', (273, 126, 751, 179), (88, 140, 44), 'PROGENITOR PSYCH'),
            *city.control(image, vision, 'ok', 'OK', (250, 648, 773, 670), (471, 651, 554, 666))]


def chooser(image, vision):
    data = research.chooser(image, vision.vision)
    caption = data['caption']
    elements = [paint.element('caption', 'text', caption['painted_label'], caption['bounds'], 'glyph-pixels')]
    for card in data['cards']:
        identity = f"card-{card['row']}-{card['column']}"
        title = card['title']
        label = title['painted_label']
        if identity == 'card-0-0':
            first = prior.glyph(image, vision, identity + '-title-1', (75, 213, 205, 234), research.work.TEAL,
                                'SECRETS OF THE', parent=identity)
            second = prior.glyph(image, vision, identity + '-title-2', (79, 236, 206, 255), research.work.TEAL,
                                 'HUMAN BRAIN', parent=identity)
            label = 'SECRETS OF THE HUMAN BRAIN'
            elements.extend((first, second))
        elif identity == 'card-0-4':
            if card['card_bounds'] != [791, 206, 970, 587]:
                raise VisionError('Original Organic Superlubricant card frame differs')
            first = prior.glyph(image, vision, identity + '-title-1', (831, 211, 922, 236), research.work.TEAL,
                                'ORGANIC', parent=identity)
            second = prior.glyph(image, vision, identity + '-title-2', (815, 236, 951, 255), research.work.TEAL,
                                 'SUPERLUBRICANT', parent=identity)
            label = 'ORGANIC SUPERLUBRICANT'
            elements.extend((first, second))
        else:
            elements.append(paint.element(identity + '-title', 'text', label, title['bounds'], 'glyph-pixels', identity))
        elements.append(paint.element(identity, 'option', label, card['card_bounds'], 'painted-card-frame'))
    if not any(element['id'] == 'card-0-4' for element in elements):
        raise VisionError('Original chooser lacks its guarded Organic Superlubricant card')
    return elements


def research_rows(raw):
    return [{'owner_slot': player['id'], 'is_human': player['is_human'], 'alive': player['alive'],
             'target_id': player['research_target'], 'accumulated': player['research_accumulated'],
             'owned_tech_ids': player['owned_tech_ids']} for player in raw['players']]


def positions(raw):
    return {group: [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'], 'tile_xy': [row['x'], row['y']]}
                    for row in raw[group]] for group in ('units', 'bases')}


def headquarters(driver, raw):
    found = []
    with closing(original.NativeMemory(driver)) as memory:
        for base in raw['bases']:
            slot = base['runtime_id']
            address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
            if memory.read(address + city.facility.FACILITY_OFFSET, 1)[0] & (1 << 1):
                found.append({'native_slot': slot, 'owner_slot': base['owner'], 'tile_xy': [base['x'], base['y']],
                              'name': memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)})
    return found


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, references, project_refs):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.references, self.project_refs, self.points = references, project_refs, []
        self.research_prompts = 0

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        slots = previous.projects.project_registry(self.driver)
        hq = headquarters(self.driver, raw)
        camera = rover.map_camera.camera(self.driver)
        credits = city.energy.balances(self.driver)
        if (self.controller.raw() != raw or previous.projects.project_registry(self.driver) != slots or
                city.energy.balances(self.driver) != credits):
            raise ProtocolError('Original TRACE750 state changed during readback')
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('bases', 'units')}
        r = research_rows(raw)
        p = positions(raw)
        bases_by_slot = {row['native_slot']: row for row in p['bases']}
        installed = [{**bases_by_slot[slot], 'registry_index': index}
                     for index, slot in enumerate(slots) if slot >= 0]
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'],
                 'faction_credits': credits, 'research': r, 'headquarters': hq,
                 'counts': {group: {str(owner): values[owner] for owner in range(1, 8)}
                            for group, values in counts.items()},
                 'registry_locations': list(slots), 'installed_projects': installed,
                 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point, 'actor_positions': p,
                   'native_actor_counts': {group: dict(values) for group, values in counts.items()}}
        ref = self.references.get(identity)
        if ref is not None:
            base = ref.get('state', ref)
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(base), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(base['world_tiles'], world['world_tiles'])
            point['uninterrupted_research'] = research_rows(base['native'])
        if identity in self.project_refs:
            recorded = self.project_refs[identity]
            point['uninterrupted_registry_matches'] = recorded['raw_location_slots'] == list(slots)
            receipt['uninterrupted_project_registry'] = recorded['raw_location_slots']
        shutil.copyfile(frame, self.folder / (identity + '.png'))
        campaign.write_json(self.folder / (identity + '.private.json'), receipt)
        self.points.append(point)
        return point

    def map_point(self, identity, raw, frame):
        elements = self.controller.hud(frame, 2100 + raw['turn'])['elements']
        if not any(item['id'] == 'turn-complete' for item in elements):
            raise VisionError('Original TRACE750 map does not show the current Turn Complete label')
        return self.record(identity, raw, frame, elements)

    def hold_ready(self):
        driver = self.driver
        observation = []
        for _ in range(8):
            selection = self.controller.context()
            if selection == {'mode': 0, 'selected_native_slot': -1}:
                return observation
            if selection['mode'] != 1 or prior.diplomacy.native_diplomacy(driver)['modal']:
                raise ProtocolError('Original TRACE750 is awaiting an unrelated control')
            raw = self.controller.raw()
            owned = [dict(row) for row in raw['units'] if row['owner'] == 1]
            rover.production.read_home_bases(driver, owned)
            source, = (row for row in owned if row['runtime_id'] == selection['selected_native_slot'])
            before = {'native_slot': source['runtime_id'], 'owner_slot': source['owner'],
                      'tile_xy': [source['x'], source['y']], 'design_id': source['prototype_id'],
                      'home_base_slot': source['home_base_id'], 'order': source['order_code'],
                      'movement_spent': source['movement_spent']}
            if not observation and raw['turn'] == 751 and before != {
                    'native_slot': 91, 'owner_slot': 1, 'tile_xy': [4, 38], 'design_id': 64,
                    'home_base_slot': 45, 'order': 0, 'movement_spent': 0}:
                raise ProtocolError('Original TRACE750 selected ready actor differs from its source')
            original.base.raw_key(driver, 'h')
            time.sleep(.35)
            after, = (row for row in self.controller.raw()['units'] if row['runtime_id'] == source['runtime_id'])
            if (after['owner'], after['x'], after['y'], after['order_code']) != (1, source['x'], source['y'], 2):
                raise ProtocolError('Original TRACE750 Hold transition differs')
            observation.append({'key': 'h', 'actor': before, 'new_order': after['order_code']})
        raise ProtocolError('Original TRACE750 ready units remained after bounded Hold inputs')

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if prior.diplomacy.native_diplomacy(driver)['modal']:
            raise ProtocolError('Original TRACE750 cannot advance with an unverified pre-turn modal')
        held = self.hold_ready()
        if held:
            self.points[-1]['hold_commands'] = held
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        current_year = 2099 + target
        elements = self.controller.hud(ready, current_year)['elements']
        label, = (item for item in elements if item['id'] == 'turn-complete')
        click = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= click[0] < right and top <= click[1] < bottom):
            raise VisionError('Original TRACE750 Turn Complete point misses the measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, prior_world, chosen = time.monotonic() + 55, None, False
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
                raise ProtocolError('Original TRACE750 advanced too far')
            if modal:
                prior_world = None
                if self.research_prompts < 2 and raw['turn'] in (target - 1, target):
                    inspect, name, control, xy = (
                        (breakthrough, 'progenitor-psych', 'ok', (512, 658)),
                        (chooser, 'research-chooser', 'card-0-4', (879, 278)))[self.research_prompts]
                    try:
                        elements = inspect(prior.screenshot(poll, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record(name, raw, poll, elements)
                        if point['modal'] != 1:
                            raise ProtocolError('Original TRACE750 research paint no longer has a live modal')
                        city.click(driver, point, control, xy)
                        point['research_click'] = point.pop('input')
                        self.research_prompts += 1
                        chosen = self.research_prompts == 2
            elif raw['turn'] == target:
                if chosen and prior_world is None:
                    try:
                        self.map_point('after-research', raw, poll)
                    except VisionError:
                        time.sleep(.3)
                        continue
                if raw == prior_world:
                    self.map_point(f'MY{2100 + target}', raw, poll)
                    return
                prior_world = raw
            time.sleep(.3)
        stalled = self.controller.raw()
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json',
                            {'registry_locations': previous.projects.project_registry(driver),
                             'state': self.controller.world(stalled)})
        raise ProtocolError('Original TRACE750 stopped at an unverified pending screen or unstable world')


def capture(args, fixture, folder):
    save, session, references, project_refs = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE750 runtime differs from its sealed original')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(p.is_file() and p.suffix.casefold() == '.sav' for p in saves.iterdir()):
            raise ProtocolError('Original TRACE750 private fixture already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE750 setup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = deployment.load(driver, vision, folder, save, fixture)
        trace = Trace(driver, vision, folder, saves, fixture, references, project_refs)
        trace.map_point('MY2851', raw, folder / 'reloaded-map.png')
        if raw != references['MY2851']['state']['native']:
            raise ProtocolError('Original TRACE750 loaded native world differs from the original Save prefix')
        for year in fixture['years'][1:]:
            trace.advance(year - 2100)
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
        raise ProtocolError('Original TRACE750 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE750 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE750 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Hive research replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE750 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
