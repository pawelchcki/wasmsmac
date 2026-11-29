#!/usr/bin/env python3
"""Record the original stock campaign after a single declared population byte."""

import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_base_decisions_win as base_win
from state_trace import ai_city_growth_contract as growth
from state_trace import ai_hive_probe_theft_original as placement
from state_trace import ai_spartan_colony_population_contract as contract
from state_trace import ai_spartan_expansion_original as stock
from state_trace import workshop_aaa_tracking_original as warning
from state_trace import workshop_clean_support_original as editor
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


DIRECTORY = Path(__file__).resolve().parent
WINDOWS_HELPER = DIRECTORY / 'ai_spartan_colony_population_win.py'
original, bloom, guard, social, recon = stock.original, stock.bloom, stock.guard, stock.social, stock.prior
POPULATION_OFFSET = 6
FACTION_TABLE, FACTION_STRIDE = 0x0096C9E0, 0x20CC
DESIGN_TABLE, DESIGN_SIZE = 0x009AB868, 512 * 52
TECH_OWNERS, GAME_RNG = 0x009A6670, 0x009BB568


def fingerprint():
    digest = hashlib.sha256((stock.fingerprint() + warning.fingerprint()).encode())
    paths = (Path(__file__), WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT,
             contract.PREFIX_RECORD, DIRECTORY / 'ai_city_growth_win.py', Path(growth.SOURCE),
             Path(placement.__file__), Path(editor.__file__))
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()


class PopulationDriver(recon.ReconUseDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def historical_world(driver, vision, directory, prior_points, timeline):
    original.timing.hold_units(driver)
    raw = original.native(driver)
    _, start_tiles = guard.snapshot(driver, raw)
    guard.stage(driver, raw, timeline)
    first, frozen, samples = {}, {}, {}
    needed = {point['id'] for point in prior_points}
    rounds = directory / 'stock-rounds-private'
    rounds.mkdir()
    for turn in range(2, contract.BASE_TURN + 1):
        year, phase = 2100 + turn, f'resolved-{2100 + turn}'
        original.timing.hold_units(driver)
        bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
        if year == 2112:
            recon.prior.gaian_research_round(driver, vision, directory)
            raw = original.native(driver)
        else:
            driver.click(890, 584)
            raw = bloom.capture.settled_round(driver, vision, directory, year)
        stock.record_round(raw, turn, rounds / f'{year}.json')
        if phase in needed or phase in stock.contract.PHASES:
            frame = recon.map_state(driver, vision, directory, year)
            if phase in needed:
                frozen[phase] = stock.frozen_state(frame, start_tiles)
            if phase in stock.contract.PHASES:
                samples[phase] = frame
        if year == 2119:
            frame = recon.proposal(driver, vision, directory)
            frozen[recon.contract.PROPOSAL] = stock.frozen_state(frame, start_tiles)
            follow = directory / 'after-stock-proposal'
            follow.mkdir()
            bloom.capture.settled_round(driver, vision, follow, year)
            frame = recon.map_state(driver, vision, follow, year)
            frozen[recon.contract.DECLINED] = stock.frozen_state(frame, start_tiles)
    _, first_tiles = samples[stock.contract.PHASES[0]]
    for phase, (state, tiles) in samples.items():
        first[phase] = dict(state, terrain=stock.contract.terrain(first_tiles, tiles),
                            native_entity_locations=social.locations(state, tiles))
    return frozen, first, samples[stock.contract.PHASES[-1]]


def read_block(memory, start, size):
    return b''.join(memory.read(start + offset, min(512, size - offset)) for offset in range(0, size, 512))


def footprint(memory, raw):
    grid = memory.image_word(bloom.locations.MAP_TILE_POINTER)
    definitions = {
        'bases': (memory.address(base_win.BASE_TABLE), base_win.BASE_STRIDE * len(raw['bases'])),
        'actors': (memory.address(base_win.debug.UNIT_TABLE), base_win.debug.UNIT_STRIDE * len(raw['units'])),
        'factions': (memory.address(FACTION_TABLE), FACTION_STRIDE * 8),
        'designs': (memory.address(DESIGN_TABLE), DESIGN_SIZE),
        'terrain': (grid, stock.contract.TILE_COUNT * bloom.locations.MAP_RECORD_BYTES),
        'technologies': (memory.address(TECH_OWNERS), 89),
        'editor-flags': (memory.address(editor.SCENARIO), 4),
        'game-rng': (memory.address(GAME_RNG), 4),
    }
    records = {name: read_block(memory, address, size) for name, (address, size) in definitions.items()}
    if memory.image_word(bloom.locations.MAP_TILE_POINTER) != grid:
        raise ProtocolError('Original Spartan footprint moved its native map allocation')
    return records


def private_footprint(driver, raw):
    memory = original.NativeMemory(driver)
    try:
        return footprint(memory, raw)
    finally:
        memory.close()


def fixture_byte(driver, baseline, raw):
    city = raw['bases'][contract.BASE_SLOT]
    if ((raw['turn'], city['runtime_id'], city['owner'], [city['x'], city['y']], city['population'],
         city['specialists'], city['worked_mask'], city['raw_nutrients'], city['raw_minerals'], city['project_id'])
            != (68, 4, 5, contract.CAPITAL, 1, 1, 1, 0, 49, 0)):
        raise ProtocolError('Original Spartan population fixture missed the declared settled city')
    memory = original.NativeMemory(driver)
    process = Path(memory.file.name).parent
    offset = contract.BASE_SLOT * base_win.BASE_STRIDE + POPULATION_OFFSET
    address = memory.address(base_win.BASE_TABLE + offset)
    try:
        with Path(memory.file.name).open('r+b', buffering=0) as fd:
            os.kill(int(process.name), signal.SIGSTOP)
            try:
                placement.wait_private_stop(process)
                before = footprint(memory, raw)
                if before != baseline or before['bases'][offset] != 1:
                    raise ProtocolError('Original Spartan population pre-write changed an unplanned native field')
                expected = dict(before, bases=before['bases'][:offset] + b'\x02' + before['bases'][offset + 1:])
                if os.pwrite(fd.fileno(), b'\x02', address) != 1 or footprint(memory, raw) != expected:
                    raise ProtocolError('Original Spartan population fixture changed more than the declared byte')
            finally:
                os.kill(int(process.name), signal.SIGCONT)
    finally:
        memory.close()
    after = deepcopy(raw)
    after['bases'][contract.BASE_SLOT].update(population=2, workers=1)
    if original.native(driver) != after or private_footprint(driver, after) != expected:
        raise ProtocolError('Original Spartan population fixture failed exact post-resume readback')
    return expected


def private_guard(directory, phases):
    (directory / 'fixture-bytes.private.json').write_text(json.dumps({
        phase: {key: value.hex() for key, value in proof.items()} for phase, proof in phases.items()
    }, separators=(',', ':')) + '\n')


def native_resources(records):
    offset = contract.BASE_SLOT * base_win.BASE_STRIDE
    return growth.decode_base(records['bases'][offset:offset + base_win.BASE_STRIDE])


def decorate(frame, baseline_tiles, resources, flags):
    state, tiles = frame
    return dict(state, terrain=stock.contract.terrain(baseline_tiles, tiles), native_entity_locations=social.locations(state, tiles),
                spartan_resources=resources, native_editor_flags={
                    'raw': flags, 'active': bool(flags & 0x40), 'used': bool(flags & 0x20),
                })


def measure_warning(driver, vision, directory):
    return recon.rendering.frame(driver, vision, directory / 'editor-warning.png',
                                 lambda image: warning.editor_warning(image, vision, 0))


def extension(driver, vision, directory, stock_frame):
    _, tiles = stock_frame
    raw = original.native(driver)
    baseline = private_footprint(driver, raw)
    flags = int.from_bytes(baseline['editor-flags'], 'little')
    if flags != 2:
        raise ProtocolError('Original stock route did not retain its observed inactive and unused editor flag')
    records = {'stock': baseline}
    frames = {contract.PHASES[0]: decorate(stock_frame, tiles, native_resources(baseline), flags)}
    original.base.raw_key(driver, 'ctrl+k')
    layout = measure_warning(driver, vision, directory)
    if original.native(driver) != raw or private_footprint(driver, raw) != baseline:
        raise ProtocolError('Original editor warning changed the guarded stock state')
    opened = dict(frames[contract.PHASES[0]], terrain=stock.contract.terrain(tiles, tiles.copy()))
    del opened['capital_guard_presentation']
    opened['editor_warning_presentation'] = layout
    frames['editor-warning'] = opened
    ok, = [row for row in layout['elements'] if row['id'] == 'editor-ok']
    left, top, right, bottom = ok['bounds']
    driver.click((left + right) // 2, (top + bottom) // 2)
    controls = directory / 'after-editor-cancel'
    controls.mkdir()
    closed = recon.map_state(driver, vision, controls, 2168)
    records['cancelled'] = private_footprint(driver, raw)
    if original.native(driver) != raw or records['cancelled'] != baseline or closed != stock_frame:
        raise ProtocolError('Original editor No did not restore the complete stock checkpoint')
    frames['editor-cancelled'] = decorate(closed, tiles, native_resources(baseline), flags)
    records['population-input'] = fixture_byte(driver, baseline, raw)
    prepared = directory / 'after-population-input'
    prepared.mkdir()
    frame = recon.map_state(driver, vision, prepared, 2168)
    frames['population-input'] = decorate(frame, tiles, native_resources(records['population-input']), flags)
    private_guard(directory, records)
    for year in (2169, 2170):
        original.timing.hold_units(driver)
        bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
        driver.click(890, 584)
        active = bloom.capture.settled_round(driver, vision, directory, year)
        frame = recon.map_state(driver, vision, directory, year)
        proof = private_footprint(driver, active)
        frames[f'resolved-{year}'] = decorate(frame, tiles, native_resources(proof),
                                             int.from_bytes(proof['editor-flags'], 'little'))
        (directory / f'raw-{year}.private.json').write_text(json.dumps(active, separators=(',', ':')) + '\n')
    receipt = {'base_slot': 4, 'native_byte_offset': POPULATION_OFFSET, 'before': 1, 'after': 2,
               'editor_cancelled_exact': True, 'guarded_bytes': {key: len(val) for key, val in baseline.items()}}
    return frames, receipt


def capture(args, case, older, previous, guard_fixture, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = PopulationDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for item in maps.iterdir():
            if item.is_file() and item.suffix.casefold() == '.mp':
                item.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan population observer did not arm at world generation')
        frozen, earlier, baseline = historical_world(driver, vision, directory, older, guard_fixture)
        for checkpoint in previous:
            identity = checkpoint['id']
            expected = {key: val for key, val in checkpoint['state'].items() if key != 'spartan_expansion_trace'}
            if earlier[identity] != expected:
                raise ProtocolError(f'Original Spartan population missed its frozen stock world at {identity}')
        frames, receipt = extension(driver, vision, directory, baseline)
        events = driver.finish()
        stock.contract.check_prefix(frozen, older, events)
        shared = [row for row in events if 38 <= row['turn'] < contract.BASE_TURN]
        if shared != previous[-1]['state']['spartan_expansion_trace']['events']:
            raise ProtocolError('Original Spartan population changed the frozen stock decision timeline')
        points = [dict(spec, state=frames[spec['id']]) for spec in case['input']['checkpoints']]
        tail = [row for row in events if row['turn'] >= contract.BASE_TURN]
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': tail, 'receipt': receipt},
                                                            indent=2) + '\n')
        points[-1]['state']['spartan_colony_population_trace'] = contract.normalize(points, fixture, tail, receipt)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_stock_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output
    finally:
        if driver is not None:
            driver.close()
        observer.vision.close()
        vision.vision.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Spartan population case')
    initial = fingerprint()
    case, = request['cases']
    guard_id = case['input']['fixture']['guard_first_case']
    guard_fixture = next(row['input']['fixture'] for row in read_json(guard.contract.CASES)['cases']
                         if row['id'] == guard_id)
    older = recon.prior.frozen(stock.contract.PREFIX_RECORD, recon, stock.contract.PREFIX_CASE)
    previous = recon.prior.frozen(contract.PREFIX_RECORD, stock, contract.PREFIX_CASE)
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='spartan-colony-population-', dir=args.artifacts))
    metadata, output = capture(args, case, older, previous, guard_fixture, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan population recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan population capture failed: {error}', file=sys.stderr)
        raise
