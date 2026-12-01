#!/usr/bin/env python3
"""Observe the first complete original round after the Spartan aircraft appears."""

import argparse
from contextlib import ExitStack, closing
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_spartan_air_production_original as prior
from state_trace import ai_turn_order_original as tracing
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
HELPER = HERE / 'ai_spartan_air_dispatch_win.py'
PRIOR_RECORD = HERE / 'observations/smacx-gog-2.0-ai-spartan-air-production.json'
CASES = HERE / 'cases/ai-spartan-air-dispatch.json'
DOCUMENT = HERE / 'ai-spartan-air-dispatch-contract.md'
original, campaign, replay = prior.original, prior.campaign, prior.replay


def fingerprint():
    digest = hashlib.sha256((prior.fingerprint() + tracing.fingerprint()).encode('ascii'))
    readers = ('ai_hive_chopper_win.py', 'ai_hive_needlejet_win.py', 'ai_hive_needlejet_loss_win.py',
               'ai_rival_attack_win.py', 'ai_rival_movement_win.py')
    for path in (Path(__file__), HELPER, CASES, DOCUMENT, PRIOR_RECORD, *(HERE / name for name in readers)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class AircraftDriver(tracing.DebugDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, (HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)

    def finish(self):
        self.stop.touch()
        if self.process.wait(timeout=15) != 0:
            raise ProtocolError('Original Spartan aircraft observer did not finish cleanly')
        rows = [json.loads(line) for line in self.events.read_text().splitlines()]
        if rows[:2] != [{'kind': 'started'}, {'kind': 'ready'}] or rows[-1:] != [{'kind': 'finished'}]:
            raise ProtocolError('Original Spartan aircraft observer missed an armed or completed event boundary')
        return rows[2:-1]


def recorded_production():
    suite, archive = read_json(prior.CASES), read_json(PRIOR_RECORD)
    case, = suite['cases']
    if archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original dispatch requires the pinned repeat-backed production source')
    return case['input'], validate_observations(archive, suite)[case['id']]


def point(driver, vision, directory, controller, raw, year):
    state = controller.world(raw)
    if controller.raw() != raw or state['all_faction_diplomacy']['modal']:
        raise ProtocolError('Original aircraft world is not stable at the named boundary')
    prior.production.read_home_bases(driver, raw['units'])
    focus = prior.subject(state)
    del focus['research_accumulated'], focus['research_target']
    anchors = prior.anchors
    with closing(original.NativeMemory(driver)) as memory:
        camera = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
        address = anchors.BASES_ADDRESS + prior.BASE * anchors.BASE_RECORD_BYTES + anchors.BASE_NAME_OFFSET
        base = memory.text(memory.address(address))
        project = prior.opening.project_name(memory, focus['base']['project'])
    frame = controller.screen(f'my{year}-map')
    painted = prior.hive_trace.measured_map.MEASURED.surface(replay.screenshot(frame, vision), {}, vision)
    if next(row['label'] for row in painted if row['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original aircraft year paint differs from the native boundary')
    campaign.write_json(directory / f'my{year}.private.json', state)
    return {'id': f'MY{year}', 'year': year, 'native_turn': raw['turn'], 'sparta': focus, 'base_name': base,
            'project_name': project, 'world': prior.traced_world(state), 'camera': camera,
            'pixel_origin_xy': camera[5:7], 'locations': prior.location_set(painted)}


def validate_removal(before, after, events):
    if [row['kind'] for row in events] != ['removal-entry', 'removal-return']:
        raise ProtocolError('Original watched aircraft route did not contain just the removal pair')
    entry, returned = events
    bird, = before['sparta']['aircraft']
    actor = entry['aircraft']
    matching = {'slot': 'runtime_id', 'owner': 'owner', 'tile': 'tile', 'prototype_id': 'prototype_id',
                'home_base_id': 'home_base_id', 'damage': 'damage', 'order': 'order_code', 'work': 'work'}
    if (entry['victim'] != actor or not entry['aircraft_is_victim'] or not entry['via_destroy_wrapper'] or
            entry['known_crash_chain'] or any(actor[key] != bird[field] for key, field in matching.items()) or
            (bird['movement_spent'], actor['movement_spent']) != (30, 0) or
            (entry['turn'], entry['active'], entry['unit_count']) != (374, 5, 46) or
            (returned['turn'], returned['active'], returned['unit_count'], returned['removed_slot'], returned['aircraft']) !=
            (374, 5, 45, 45, None)):
        raise ProtocolError('Original removal call does not prove continuity of its specific healthy aircraft')
    if (after['sparta'] != dict(before['sparta'], aircraft=[]) or
            (before['base_name'], before['project_name']) != (after['base_name'], after['project_name'])):
        raise ProtocolError('Original Spartan aircraft registry, native home or settled removal result differs')
    return [{key: value for key, value in row.items() if key not in ('caller_return', 'destroy_caller_return')}
            for row in events]


def comparison(record, source):
    actual = record['world']
    constituents = {**actual['native'], 'units': [{key: value for key, value in row.items() if key != 'home_base_id'}
                                                  for row in actual['native']['units']]}
    return prior.shared.comparison(prior.shared.comparable_world(source), dict(actual, native=constituents))


def capture(args, directory, fixture):
    if campaign.digest(PRIOR_RECORD) != fixture['production_record_sha256']:
        raise ProtocolError('Original dispatch source needs the exact settled production record')
    production_fixture, accepted = recorded_production()
    source, session, _references, _history = prior.read_inputs(args.inputs, production_fixture)
    primary = read_json(replay.private_source(args.primary, fixture['primary_my2475_receipt_sha256']))['state']
    if primary['native']['turn'] != 375 or prior.subject(primary)['aircraft']:
        raise ProtocolError('Original primary MY2475 is not the independent absence checkpoint')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Original Spartan dispatch needs 4 GiB of disposable scratch')
    with ExitStack() as cleanup:
        observer = original.base.FactionVision()
        vision = prior.ProductionVision(directory)
        cleanup.callback(observer.vision.close)
        cleanup.callback(vision.vision.close)
        driver = AircraftDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Spartan observer uses the wrong original runtime')
        game = driver.work / 'game'
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Spartan observer has an unrelated private save')
        copied = saves / source.name
        shutil.copyfile(source, copied)
        copied.chmod(0o600)
        map_bytes = prior.pods.farm_resource_map(campaign.SITES)
        if hashlib.sha256(map_bytes).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Spartan observer uses the wrong starting map')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        (maps / 'PLANET.MP').write_bytes(map_bytes)
        prior.workshop.setup(driver, observer, vision, directory, production_fixture['seed'])
        raw, loaded = prior.load(driver, vision, directory, copied, production_fixture['years'][0])
        controller = campaign.Campaign(driver, vision, directory, saves)
        snapshots = []
        for index, year in enumerate(production_fixture['years']):
            if index:
                raw, _ = replay.advance(driver, vision, directory, controller, year)
            observed = point(driver, vision, directory, controller, raw, year)
            frozen = {key: value for key, value in accepted['trace'][index].items() if key in observed}
            diff = [field for field in observed if observed[field] != frozen[field]]
            if diff:
                raise ProtocolError(f'Original aircraft production checkpoint MY{year} differs in {diff}')
            snapshots.append(observed)
        campaign.write_json(directory / 'aircraft-dispatch-prefix.json', snapshots)
        load_identity = ('initial_native_turn', 'summary_native_turn', 'original_file')
        if any(loaded[key] != accepted['load'][key] for key in load_identity) or vision.events != accepted['events']:
            raise ProtocolError('Original aircraft dispatch changed the source save identity or original notices')
        before = snapshots[-1]
        actor, = before['sparta']['aircraft']
        if (actor, before['sparta']['design']) != (accepted['trace'][-1]['sparta']['aircraft'][0], prior.PROTOTYPE):
            raise ProtocolError('Original aircraft diverged from its proven aircraft birth')
        driver.arm_after_hold(actor['runtime_id'])
        raw, acknowledgments = replay.advance(driver, vision, directory, controller, 2475)
        if acknowledgments or vision.events != accepted['events']:
            raise ProtocolError('Original aircraft observer saw an unexpected final dialog')
        after = point(driver, vision, directory, controller, raw, 2475)
        events = driver.finish()
        measured_events = validate_removal(before, after, events)
        comparison_to_primary = comparison(after, primary)
        primary_focus = prior.subject(primary)
        if primary_focus['base'] != after['sparta']['base'] or primary_focus['design'] != after['sparta']['design']:
            raise ProtocolError('Original primary MY2475 differs in the aircraft design or home city')
        for path in (source, copied):
            replay.private_source(path, fixture['source_save_sha256'])
        output = {'before': before, 'after': after, 'events': measured_events,
                  'production_prefix_years': production_fixture['years'], 'primary_subject': primary_focus,
                  'comparison_to_primary_campaign': comparison_to_primary,
                  'observed_paths': {'aircraft_dispatch_entries': 0, 'aircraft_coordinate_writes': 0,
                                     'aircraft_battle_compute_entries': 0, 'other_preceding_slot_compactions': 0}}
        metadata = dict(driver.metadata, source_save_sha256=fixture['source_save_sha256'],
                        source_production_sha256=fixture['production_record_sha256'],
                        source_primary_sha256=fixture['primary_my2475_receipt_sha256'], map_sha256=session['map_sha256'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--primary', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Spartan aircraft removal request')
    case, = request['cases']
    prior_hash = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original aircraft removal requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, directory, case['input'])
    if fingerprint() != prior_hash:
        raise ProtocolError('Original Spartan aircraft removal recorder changed during recording')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=prior_hash),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan dispatch failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
