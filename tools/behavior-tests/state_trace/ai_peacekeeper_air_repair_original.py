#!/usr/bin/env python3
"""Replay an original Peacekeeper aircraft returning from its captured base."""

import argparse
from contextlib import ExitStack
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_peacekeeper_air_sortie_original as sortie
from ui import scout_patrol_locations_original as projection
from ui.vision import VisionError, consensus

HERE = Path(__file__).resolve().parent
HELPER = HERE / 'ai_peacekeeper_air_repair_win.py'
CASES = HERE / 'cases/ai-peacekeeper-air-repair.json'
DOCUMENT = HERE / 'ai-peacekeeper-air-repair-contract.md'
original, prior, replay, campaign = sortie.original, sortie.prior, sortie.replay, sortie.campaign
paint = sortie.paint
START_TILE = [1, 53]
HQ_TILE = [14, 60]
HOME_TILE = [18, 60]
FLIGHT = [[3, 53], [5, 53], [7, 53], [9, 53], [10, 54], [11, 55], [12, 56], [13, 57], [14, 58], HQ_TILE]


def fingerprint():
    digest = hashlib.sha256(sortie.fingerprint().encode('ascii'))
    for path in (Path(__file__), HELPER, CASES, DOCUMENT, Path(projection.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()



class RepairDriver(sortie.SortieDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, (HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Peacekeeper repair needs owner-only input files')
    files = {name: read_json(replay.private_source(folder / name, digest)) for name, digest in fixture['source_files'].items()}
    wanted = fixture['save']
    save = replay.private_source(folder / wanted['filename'], wanted['sha256'])
    receipt = files['save-460.private.json']
    if (receipt['native_turn'], receipt['year'], receipt['byte_count'], receipt['sha256'], Path(receipt['path']).name) != (
            wanted['native_turn'], fixture['years'][0], wanted['byte_count'], wanted['sha256'], wanted['filename']) or (
            save.stat().st_size != wanted['byte_count']):
        raise ProtocolError('Original Peacekeeper repair is missing the exact sealed T460 save')
    session = files['session.private.json']
    if session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or session['seed'] != 1:
        raise ProtocolError('Original Peacekeeper repair setup differs from its campaign source')
    return save, session, {year: files[f'my{year}.private.json']['state'] for year in fixture['years']}


def visible_origin(point, image, vision):
    camera = point['camera']
    raw_map = point['world']['native']['map']
    if camera[3:7] != [32, 40, 0, 0] or raw_map['width'] != 40:
        raise ProtocolError('Original visible Morgan Collections camera or wrap changed')
    wrapped = [START_TILE[0] + raw_map['width'], START_TILE[1]]
    center = projection.pixel_for(wrapped, camera)
    x, y = center
    area = (x - 67, y + 17, x + 58, y + 30)
    color = (164, 176, 232)
    bounds = paint.bounds(image, area, {color})
    crop = image.crop(bounds)
    ocr = vision.vision
    mask = ocr.Image.new('L', crop.size, 255)
    mask.putdata([0 if pixel == color else 255 for pixel in crop.getdata()])
    mask = ocr.ImageOps.expand(mask, 8, 255)
    label = consensus([ocr.text(mask.resize((mask.width * scale, mask.height * scale),
                                           ocr.Image.Resampling.NEAREST)) for scale in (3, 4, 5)])
    if label != point['base_names']['15'].upper():
        raise VisionError('Original Morgan Collections map ink differs from the native base name')
    glyph = paint.element('morgan-collections-map-label', 'text', label, bounds, 'glyph-pixels')
    point['locations']['elements'].append({**glyph, 'tile': START_TILE})
    return {'viewport_size': point['locations']['size'], 'tile': START_TILE,
            'base_slot': 15, 'aircraft_slot': 39, 'occupied_tile_viewport_point': center}


def validate_route(points, events):
    checks = [
        (39, START_TILE, 4, 0), (37, START_TILE, 4, 2), (36, HQ_TILE, 0, 0),
    ]
    for point, expected in zip(points, checks, strict=True):
        faction = point['peacekeepers']
        actor, = faction['aircraft']
        primary, = point['primary_aircraft']
        if (faction['prototype'] != sortie.PROTOTYPE or faction['human'] or
                (actor['runtime_id'], actor['tile'], actor['damage'], actor['order_code']) != expected or
                (actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['work'], actor['movement_spent']) !=
                (7, 458, 17, 0, 36) or {key: value for key, value in actor.items() if key != 'home_base_id'} != primary):
            raise ProtocolError('Original Peacekeeper repair focal state differs from the sealed original route')
        cities = {row['base_slot']: row for row in point['world']['queues']}
        for slot, tile, name in ((6, HQ_TILE, 'U.N. Headquarters'), (15, START_TILE, 'Morgan Collections'),
                                 (17, HOME_TILE, 'U.N. Equality Village')):
            row = cities[slot]
            if (row['owner'], row['tile'], point['base_names'][str(slot)]) != (7, tile, name):
                raise ProtocolError('Original Peacekeeper occupied bases or native home differ')
    removals = [row for row in events if row['kind'].startswith('removal-')]
    if [row['kind'] for row in removals] != ['removal-entry', 'removal-return'] * 3:
        raise ProtocolError('Original Peacekeeper repair lost a paired removal call')
    for index, (entry, leave) in enumerate(zip(removals[::2], removals[1::2], strict=True)):
        if (entry['aircraft_is_victim'] or
                leave['aircraft'] != dict(entry['aircraft'], slot=38 - index) or
                (entry['victim']['slot'], entry['unit_count']) != (leave['removed_slot'], leave['unit_count'] + 1)):
            raise ProtocolError('Original Peacekeeper repair lost continuity during native compaction')
    damage, = (row for row in events if row['kind'] == 'aircraft-damage-write')
    before_damage = events[events.index(damage) - 1]
    after_damage = events[events.index(damage) + 1]
    if ((damage['turn'], damage['active'], damage['previous_damage'], damage['inside_dispatch']) != (462, 7, 4, False) or
            damage['source'] != 'indexed-vehicle-damage-byte-store' or
            (before_damage['kind'], before_damage['aircraft']['damage']) != ('removal-return', 4) or
            (after_damage['kind'], after_damage['actor']) != ('aircraft-action-entry', damage['actor']) or
            (damage['actor']['damage'], damage['actor']['tile'], damage['actor']['slot']) != (0, START_TILE, 36)):
        raise ProtocolError('Original Peacekeeper damage write no longer precedes dispatch from Morgan Collections')
    actions = [row for row in events if row['kind'].startswith('aircraft-action-')]
    writes = [row for row in events if row['kind'] == 'aircraft-coordinate-write']
    tiles = [row['actor']['tile'] for row in writes if row['write'] == 'drop-y' and 'tile' in row['actor']]
    if ([row['kind'] for row in actions] != ['aircraft-action-entry', 'aircraft-action-return'] * 11 or
            [row['turn'] for row in actions] != [461] * 2 + [462] * 20 or
            len(writes) != 84 or not all(row['inside_dispatch'] for row in writes) or tiles != FLIGHT or
            (actions[1]['actor']['tile'], actions[1]['actor']['damage']) != (START_TILE, 4) or
            (actions[-1]['actor']['tile'], actions[-1]['actor']['damage']) != (HQ_TILE, 0)):
        raise ProtocolError('Original Peacekeeper aircraft dispatch or tile route differs')
    return {'damage_write_count': 1, 'coordinate_write_count': len(writes), 'tracked_compactions': len(removals) // 2,
            'stationary_dispatch_count': 1, 'flight_dispatch_count': 10, 'completed_tiles': [{'tile': tile} for tile in tiles]}


def capture(args, directory, fixture):
    source, session, references = inputs(args.inputs, fixture)
    save_sha = fixture['save']['sha256']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Original Peacekeeper repair requires 4 GiB of disposable scratch')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), sortie.SortieVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = RepairDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Peacekeeper repair runtime differs from its campaign')
        game = driver.work / 'game'
        components = sortie.rules(game)
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Peacekeeper repair has an unrelated save in its selector')
        copied = saves / source.name
        shutil.copyfile(source, copied)
        copied.chmod(0o600)
        replay.private_source(copied, save_sha)
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if hashlib.sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Peacekeeper repair preview map differs')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2561)
        controller = campaign.Campaign(driver, vision, directory, saves)
        points = []
        for year in references:
            if year != 2561:
                raw, acknowledged = replay.advance(driver, vision, directory, controller, year)
                if acknowledged:
                    raise ProtocolError('Original Peacekeeper repair route has an unexpected adjacent dialog')
            observed = sortie.point(driver, vision, directory, controller, raw, year)
            wanted = sortie.focus(references[year])
            observed['comparison_to_primary_campaign'] = sortie.launch.comparison(observed, references[year])
            observed['primary_aircraft'] = wanted['aircraft']
            points.append(observed)
            if year == 2561:
                if not all(observed['comparison_to_primary_campaign']['native_exact'].values()):
                    raise ProtocolError('Original Peacekeeper T460 load did not restore the sealed native world')
                frame = replay.screenshot(directory / 'my2561-map.png', vision)
                observed['visible_origin'] = visible_origin(observed, frame, vision)
                actor, = observed['peacekeepers']['aircraft']
                driver.arm_after_hold(actor['runtime_id'])
            campaign.write_json(directory / 'repair-progress.json', {'trace': points, 'notices': vision.events})
        events = driver.finish()
        outcome = validate_route(points, events)
        for path in (copied, source):
            replay.private_source(path, save_sha)
        hidden_fields = ('instruction', 'caller_return', 'destroy_caller_return')
        measured = [{key: value for key, value in row.items() if key not in hidden_fields} for row in events]
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        if vision.events:
            raise ProtocolError('Original Peacekeeper repair route has an unexpected measured modal')
        output = {'load': loaded, 'trace': points, 'events': measured, 'notices': vision.events,
                  'rules': components, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=save_sha, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Peacekeeper repair request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Peacekeeper repair requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Peacekeeper repair adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Peacekeeper repair failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
