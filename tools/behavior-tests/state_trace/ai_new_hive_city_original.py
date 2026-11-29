#!/usr/bin/env python3
"""Record the original Hive's first production in its newly founded city and capital."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_facility_maintenance_original as maintenance
from state_trace import ai_morgan_research_award_original as replay
from state_trace import ai_new_hive_city_contract as contract
from state_trace import ai_rival_founding_original as founding
from state_trace import ai_rival_research_round_original as spatial_base
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_new_hive_city_win.py')
original, stock = founding.original, founding.stock


def fingerprint():
    digest = hashlib.sha256((founding.fingerprint() + maintenance.fingerprint() + spatial_base.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, SOURCE.with_name('ai_peacekeeper_formers_win.py'),
                 contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class TwoCityDriver(founding.FoundingDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def read_prefix(case_input):
    reference, earlier, points = replay.read_archive(contract.PREFIX_RECORD, founding.CASES, founding.fingerprint())
    actions = earlier['input']['actions'] + [dict(id=f'year-{year}', kind='hold-human-and-end-turn') for year in (2105, 2106)]
    fixture = dict(earlier['input']['fixture'], profile=contract.PROFILE)
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=plan):
        raise ProtocolError('Original two-city Hive production replaced an accepted founding input or action')
    return reference, {point['id']: {key: value for key, value in point['state'].items() if key != 'founding'}
                       for point in points}


def paint_map(image, vision, year):
    if image.size != (1024, 768):
        raise VisionError('Original Hive production requires the unscaled Gaian map view')
    glyph = spatial.bloom.glyph
    return spatial.rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), spatial.bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (468, 321, 575, 336), spatial.guard.camera.BASE_LABEL_COLOR),
        'gaian-unit': glyph(image, vision, 'SCOUT PATROL', (29, 638, 135, 655), spatial.bloom.GREEN),
    })


def snapshot(driver, vision, frame, raw, baseline):
    world = stock.colony_state(driver, raw)
    tiles = founding.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    if baseline is None:
        baseline = tiles
    with vision.Image.open(frame) as image:
        paint = paint_map(image.convert('RGB'), vision, raw['turn'] + 2100)
    index = {tuple(tile[1:3]): tile for tile in tiles}
    frame.with_suffix('.tiles.private.json').write_text(json.dumps(tiles) + '\n')
    world.update(terrain=contract.location_map(baseline, tiles),
                 native_entity_locations=spatial.locations(world, tiles),
                 native_diplomacy=spatial_base.early.diplomacy.native_diplomacy(driver),
                 native_maintenance=maintenance.read_maintenance_state(driver, world), presentation=paint,
                 hive_production_tiles={str(slot): index[tuple(xy)] for slot, xy in contract.TILES.items()})
    after = original.native(driver)
    stock.production.read_home_bases(driver, after['units'])
    if after != raw:
        frame.with_suffix('.after-map.native.json').write_text(json.dumps(after, indent=2) + '\n')
        raise ProtocolError('Original two-city Hive world changed during the independently settled map read')
    return world, baseline


def capture(args, case, directory):
    reference, expected = read_prefix(case['input'])
    fixture = case['input']['fixture']
    with ExitStack() as close:
        observer = original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = founding.pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = TwoCityDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = founding.coastal_ridge_map({tuple(tile) for tile in fixture['mineral_resource_input_sites']})
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        source_sha = founding.stage_source_bonus(game, fixture)
        for key, actual in (('map_sha256', map_sha), ('hive_input_sha256', source_sha),
                            ('executable_sha256', driver.metadata['executable_sha256'])):
            if reference[key] != actual:
                raise ProtocolError('Original two-city Hive production changed a frozen map, source or executable fingerprint')
        route = [tuple(tile) for tile in fixture['observed_route_tiles']]
        raw = original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        points = []
        baseline = None
        for turn, action in enumerate(case['input']['actions'], 1):
            label = action['id']
            if turn > 1:
                if turn == 5:
                    stock.prepare_round(driver, vision, directory, label)
                    original.timing.hold_units(driver)
                    stock.opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(7)
                raw = stock.advance_round(driver, vision, directory, label, turn)
            if label in expected and founding.snapshot(driver, raw, route) != expected[label]:
                raise ProtocolError(f'Original two-city Hive production changed the frozen {label} founding world')
            if label in contract.CHECKPOINTS:
                state, baseline = snapshot(driver, vision, directory / f'{label}.png', raw, baseline)
                points.append(dict(id=label, after_action=label, state=state))
                (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
        events = driver.finish()
        points[-1]['state']['hive_two_city_production'] = contract.normalize([point['state'] for point in points], events)
        output = {'checkpoints': points}
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, hive_input_sha256=source_sha,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prefix_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original two-city Hive production case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Original two-city Hive artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original two-city Hive production recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original two-city Hive capture failed: {error}', file=sys.stderr)
        raise
