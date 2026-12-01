#!/usr/bin/env python3
"""Measure the original TRACE820 first turn and any Living Refinery authorization."""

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
from state_trace import ai_hive_living_refinery_replay_contract as contract
from state_trace import ai_hive_supercollider_replay_original as projects
from state_trace import ai_hive_late_research_replay_original as research
from state_trace import gaian_fungicidal_formers_replay_original as replay
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = projects.original, projects.prior, projects.campaign
paint, city = projects.paint, projects.city


def fingerprint():
    digest = sha256((projects.fingerprint() + research.fingerprint() + replay.fingerprint()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {tip: read_json(private(folder / row['name'], row['sha256']))['files']
             for tip, row in fixture['primary_seals'].items()}

    def sealed(tip, name, digest):
        if seals[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE820 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('820', source['name'], source['sha256'])
    receipt = read_json(sealed('820', 'save-820.private.json', source['receipt_sha256']))
    session = read_json(sealed('820', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 820 or receipt['year'] != 2921 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE820 save or session receipt differs')
    worlds = {key: {'world': read_json(sealed('830', row['name'], row['sha256']))}
              for key, row in fixture['world_sources'].items()}
    item = fixture['primary_notice_read']
    primary = read_json(sealed('830', item['name'], item['sha256']))
    if (primary['checkpoint_sha256'] != fixture['world_sources']['authorization']['sha256'] or
            primary['session_sha256'] != fixture['campaign']['session_sha256'] or
            primary['native_turn'] != 821 or primary['native_name'] != fixture['project']['name']):
        raise ProtocolError('Original Living Refinery announcement is not bound to its uninterrupted world')
    return save, session, worlds, primary


def notice(image, vision):
    elements = [
        prior.glyph(image, vision, 'title', (415, 259, 608, 280), paint.BLUE, 'NETFLASH!'),
        prior.glyph(image, vision, 'authorization', (383, 289, 848, 311), paint.BLUE,
                    'CHAIRMAN YANG OF THE HIVE HAS AUTHORIZED A SECRET PROJECT,'),
        prior.glyph(image, vision, 'codename', (383, 310, 848, 332), paint.BLUE, 'CODENAMED "THE LIVING REFINERY”.',
                    alternate='CODENAMED "THE LIVING REFINERY".'),
    ]
    elements.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439)))
    return elements


class Trace(projects.Trace):
    def __init__(self, driver, vision, folder, saves, fixture, references, primary):
        super().__init__(driver, vision, folder, saves, fixture, references)
        self.primary = primary

    def record(self, identity, raw, frame, elements):
        point = super().record(identity, raw, frame, elements)
        state_path = self.folder / (identity + '.private.json')
        saved = read_json(state_path)['state']
        tile = self.fixture['city']['tile_xy']
        grid = saved['world_tiles']
        row, = (row for row in grid['tiles'] if row[1:3] == tile)
        point['site'] = {'tile_xy': tile, **dict(zip(grid['tile_columns'], row, strict=True))}
        point['site_units'] = [entry for entry in research.positions(raw)['units'] if entry['tile_xy'] == tile]
        point['research'] = research.research_rows(raw)
        point['faction_credits'] = city.energy.balances(self.driver)
        extra = {key: point[key] for key in ('site', 'site_units', 'research', 'faction_credits')}
        if identity == 'authorization':
            point['uninterrupted_authorization'] = {
                'native_turn': self.primary['native_turn'], 'location_slot': self.primary['project_location_slot'],
                'queues': self.primary['project_city_queues']}
            extra['uninterrupted_authorization'] = self.primary
        if self.controller.raw() != raw:
            raise ProtocolError('Original TRACE820 research or location world changed during readback')
        campaign.write_json(self.folder / (identity + '.site.private.json'),
                            {'checkpoint_sha256': campaign.digest(state_path), **extra})
        return point

    def run(self):
        driver, vision = self.driver, self.vision
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1} or prior.diplomacy.native_diplomacy(driver)['modal']:
            return 'unrelated-interruption'
        ready = self.folder / 'turn-complete-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        _, label = prior.map_hud(ready, vision, 2921)['elements']
        point = self.points[-1]
        xy = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= xy[0] < right and top <= xy[1] < bottom):
            raise VisionError('Original TRACE820 Turn Complete misses its measured label')
        point['turn_input'] = {'control': label['id'], 'click_viewport_point': xy, 'toward_native_turn': 822}
        driver.click(*xy)
        frame = self.folder / 'turn-poll.png'
        deadline, stable, pending, acknowledged = time.monotonic() + 55, None, None, False
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > 822:
                raise ProtocolError('Original TRACE820 advanced beyond the first turn')
            if modal:
                stable = None
                pending = pending or time.monotonic()
                if not acknowledged:
                    try:
                        elements = notice(prior.screenshot(frame, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record('authorization', raw, frame, elements)
                        if point['modal'] != 1:
                            raise ProtocolError('Original NETFLASH paint no longer has a live modal')
                        city.click(driver, point, 'ok', (511, 432))
                        point['acknowledgment'] = point.pop('input')
                        acknowledged = True
                        pending = None
                if pending is not None and time.monotonic() - pending > 6:
                    self.record('unrelated-interruption', raw, frame, [])
                    return 'unrelated-interruption'
            elif raw['turn'] == 822:
                pending = None
                if acknowledged and stable is None:
                    try:
                        self.map_point('first-map', raw, frame)
                    except VisionError:
                        time.sleep(.3)
                        continue
                if raw == stable:
                    self.map_point('MY2922', raw, frame)
                    return 'authorization' if acknowledged else 'ordinary-turn'
                stable = raw
            time.sleep(.3)
        self.record('unsettled', self.controller.raw(), frame, [])
        return 'unsettled'


def capture(args, fixture, folder):
    save, session, refs, primary = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE820 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE820 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE820 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = replay.load(driver, vision, folder, save, fixture)
        if raw != refs['MY2921']['world']['state']['native']:
            raise ProtocolError('Original TRACE820 restored a different native world')
        trace = Trace(driver, vision, folder, saves, fixture, refs, primary)
        trace.map_point('MY2921', raw, folder / 'reloaded-map.png')
        end = trace.run()
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE820 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE820 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE820 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Living Refinery replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE820 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
