#!/usr/bin/env python3
"""Record original coastal rivals' production and first unit actions."""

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
from state_trace import ai_coastal_recruitment_contract as contract
from state_trace import ai_original_unit_design_original as registry
from state_trace import ai_pirate_seaport_rover_original as rover
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_coastal_recruitment_win.py')
original, naval, transport, stock = rover.original, rover.naval, rover.transport, rover.stock
previous = rover.previous


def fingerprint():
    digest = hashlib.sha256((rover.fingerprint() + registry.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.DOCUMENT, contract.CASES, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class RecruitmentDriver(rover.PortRoverDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def paint(image, vision, year):
    ui = transport.MAP_UI
    glyph = ui.bloom.glyph
    return ui.rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), ui.bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (485, 321, 571, 336), ui.camera.BASE_LABEL_COLOR),
        'gaia-governor': glyph(image, vision, '(GOV: COLONY POD)', (473, 334, 584, 351), ui.camera.BASE_LABEL_COLOR),
    })


def world_at(driver, vision, directory, phase, turn):
    raw = stock.advance_round(driver, vision, directory, phase, turn)
    state = naval.census(driver, raw)
    diplomacy = transport.shared.LIVE.native_diplomacy(driver)
    if diplomacy['modal'] or diplomacy['session']:
        raise ProtocolError('Original coastal recruiting did not settle on the map')
    terrain, tiles = transport.terrain_sites(driver, raw)
    state.update(diplomacy=diplomacy, terrain=terrain)
    state = previous.original_world(driver, state, tiles)
    live = registry.design_state(driver)
    morgan, = [row for row in live['registry'] if row['slot'] == 256]
    state['recruitment_projects'] = {f"base-slot:{row['base_slot']}": row for row in live['city_queues']}
    state['morgan_design'] = morgan
    state['recruitment_tiles'] = previous.named_tiles(tiles, {f'player:{owner}': tile for owner, tile in contract.CAPITALS.items()})
    frame = directory / f'{phase}-paint.png'
    driver.snapshot(frame)
    with vision.Image.open(frame) as source:
        view = paint(source.convert('RGB'), vision, turn + 2100)
    state['presentation'] = {'paint': view, 'native': transport.shared.combat_ui.native_presentation(driver)}
    (directory / f'{phase}-tiles.private.json').write_text(json.dumps(tiles) + '\n')
    return state


def old_world(state, point, *extensions):
    wanted = {key: value for key, value in point['state'].items() if key not in extensions}
    if {key: state[key] for key in wanted} != wanted:
        raise ProtocolError(f"Original coastal recruiting changed the accepted world at {point['id']}")


def replay(driver, vision, directory, fixture, boarded, returns, final, fleet):
    rover.build_foil_watched(driver, vision, directory, fixture, fleet)
    released = previous.replay_prefix(driver, vision, directory, boarded, fixture)
    old_world(released, returns[0])
    for turn, phase in enumerate(previous.contract.PHASES[1:], start=6):
        state = previous.later_world(driver, vision, directory, phase, turn)
        old_world(state, returns[turn - 5], 'pirate_delivery_return')
        tiles = read_json(directory / f'{phase}-tiles.private.json')
        state.update(rover_designs=rover.recipe(driver), rover_sites=previous.named_tiles(tiles, {'order-target': rover.contract.TARGET}))
        old_world(state, final[turn - 6], 'pirate_seaport_rover')


def capture(args, case, directory):
    contract.check_input(case['input']['fixture'])
    fixture = previous.contract.prefix_case()['input']['fixture']
    boarded_reference, boarded = previous.read_prefix()
    return_reference, earlier = rover.archived(rover.contract.PREFIX_RECORD, previous.contract.CASES, previous.fingerprint)
    fleet_reference, fleet_points = rover.archived(rover.contract.NAVAL_RECORD, naval.contract.CASES, naval.fingerprint)
    reference, known = rover.archived(contract.PREFIX_RECORD, rover.contract.CASES, rover.fingerprint)
    fleet = {point['id']: point['state'] for point in fleet_points}
    with ExitStack() as cleanup:
        driver = RecruitmentDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        observer = original.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = naval.pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = naval.coast.coastal_ridge_map({tuple(tile) for tile in fixture['mineral_resource_input_sites']})
        (maps / 'PLANET.MP').write_bytes(data)
        source = naval.stage_roster(game, fixture['roster_substitution'])
        map_sha = hashlib.sha256(data).hexdigest()
        keys = ('map_sha256', 'roster_input_sha256', 'executable_sha256')
        actual = (map_sha, source, driver.metadata['executable_sha256'])
        if any(tuple(ref[key] for key in keys) != actual
               for ref in (reference, boarded_reference, return_reference, fleet_reference)):
            raise ProtocolError('Original coastal recruiting changed the accepted map, roster source or executable')
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        replay(driver, vision, directory, fixture, boarded, earlier, known, fleet)
        worlds = [world_at(driver, vision, directory, name, turn) for turn, name in enumerate(contract.PHASES, start=8)]
        native = driver.finish()
        frozen = [row for row in native if not row['kind'].startswith('recruit-')]
        base_events = boarded[-1]['state']['pirate_boarded_trace']['events'] + earlier[-1]['state']['pirate_delivery_return']['events']
        if rover.scoped_events(frozen, base_events) != known[-1]['state']['pirate_seaport_rover']['events']:
            raise ProtocolError('Original coastal recruiting changed the accepted 133 native events')
        new = [row for row in native if row['kind'].startswith('recruit-')]
        points = [dict(point, state=world) for point, world in zip(case['input']['checkpoints'], worlds, strict=True)]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=new), indent=2) + '\n')
        worlds[-1]['coastal_recruitment'] = contract.normalize(points, case['input']['fixture'], new)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, roster_input_sha256=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_seaport_rover_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original coastal recruitment case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original coastal recruiting recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original coastal recruiting capture failed: {error}', file=sys.stderr)
        raise
