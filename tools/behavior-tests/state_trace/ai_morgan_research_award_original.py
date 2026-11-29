#!/usr/bin/env python3
"""Record Morgan Industries' original Industrial Economics award and following research target."""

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

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_first_research_targets_original as early
from state_trace import ai_later_opening_original as later, ai_morgan_free_market_original as market
from state_trace import ai_morgan_research_award_contract as contract
from state_trace import ai_opening_original as opening, ai_technology_original as technology, original
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui import social_engineering_original as social
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_morgan_research_award_win.py')


def fingerprint():
    digest = hashlib.sha256((early.fingerprint() + market.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.MARKET_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class AwardDriver(technology.TechnologyDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def read_archive(record_path, suite_path, fingerprint):
    suite, record = read_json(suite_path), read_json(record_path)
    case, = suite['cases']
    if record['repeat'] != 2 or record['reference']['adapter_sha256'] != fingerprint:
        raise ProtocolError('Original Morgan award requires the archived source identity and exact repeated worlds')
    points = validate_observations(record, suite)[case['id']]['checkpoints']
    return record['reference'], case, points


def read_prefix(case_input):
    reference, old, points = read_archive(contract.PREFIX_RECORD, later.CASES, later.fingerprint())
    market_reference, _, market_points = read_archive(contract.MARKET_RECORD, market.contract.CASES, market.fingerprint())
    for key in ('map_sha256', 'executable_sha256'):
        if reference[key] != market_reference[key]:
            raise ProtocolError('Original Morgan award frozen archives disagree on their map or executable')
    actions = old['input']['actions'][:8]
    fixture = dict(old['input']['fixture'], profile=contract.PROFILE)
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=plan):
        raise ProtocolError('Original Morgan award replaced a declared input, action or checkpoint')
    return reference, points[:8], {row['state']['turn']: row['state'] for row in market_points}


def native_names(driver):
    memory = original.NativeMemory(driver)
    try:
        return {str(tech): memory.text(memory.image_word(technology.TECH_DEFINITIONS + tech * technology.TECH_STRIDE + 4))
                for tech in contract.TECH_IDS}
    finally:
        memory.close()


def read_map(driver, vision, frame, raw, world, baseline, comparison):
    tiles = early.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    if baseline is None:
        baseline = tiles
    with vision.Image.open(frame) as image:
        view = spatial.map_paint(image.convert('RGB'), vision, raw['turn'] + 2100)
    opened, _, models = social.read_social(driver)
    social_state = {f'player:{owner}': model for owner, model in models.items()}
    wallet = early.diplomacy.native_diplomacy(driver)
    if (opened or social_state != comparison['social_engineering']
            or any(row['energy'] != wallet['relationships'][owner]['energy'] for owner, row in social_state.items())):
        raise ProtocolError('Original Morgan award disagreed with the independent settled treasury or policy archive')
    world.update(terrain=early.census.terrain(baseline, tiles),
                 native_entity_locations=spatial.locations(world, tiles),
                 native_diplomacy=wallet, social_engineering=social_state, presentation=view)
    current = original.native(driver)
    later.production.read_home_bases(driver, current['units'])
    if current != raw:
        frame.with_suffix('.after-map.native.json').write_text(json.dumps(current, indent=2) + '\n')
        raise ProtocolError('Original Morgan award world changed during the settled map read')
    return baseline


def capture(args, case, directory):
    reference, expected, market_states = read_prefix(case['input'])
    with ExitStack() as close:
        observer = original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = original.transport.base.ContextVision()
        close.callback(vision.vision.close)
        driver = AwardDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original Morgan award changed the frozen map or executable')
        first = original.setup(driver, observer, vision, directory, case['input']['fixture']['reference_rng_seed'])
        identities = later.AdditiveOpeningIdentity(first)
        previous = baseline = None
        points = []
        for turn, old in enumerate(expected, 1):
            label = old['id']
            if turn > 1:
                original.timing.hold_units(driver)
                if turn == 8:
                    opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(4)
                opening.next_turn(driver, vision, directory, label, turn)
            frame = directory / f'{label}.png'
            raw = original.stable(driver, vision, frame, 45, turn)
            world = identities.observe(driver, raw, previous)
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if world != old['state']:
                raise ProtocolError(f'Original Morgan award changed the frozen {label} world')
            if label in contract.CHECKPOINTS:
                baseline = read_map(driver, vision, frame, raw, world, baseline, market_states[turn])
                points.append(dict(id=label, after_action=label, state=world))
            previous = raw
            (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        names = native_names(driver)
        definition = market.read_model(driver, {'category': 1, 'model': 1, 'availability_tech': 45})
        events = driver.finish()
        points[-1]['state']['morgan_research_award'] = contract.normalize(
            [point['state'] for point in points], events, names, definition, market_states)
        output = {'checkpoints': points}
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        validate_reference_output(output, case['input'])
        reference = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256,
                         opening_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest(),
                         policy_sha256=hashlib.sha256(contract.MARKET_RECORD.read_bytes()).hexdigest())
        return reference, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Morgan research award case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Original Morgan research award artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Morgan award recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Morgan research award capture failed: {error}', file=sys.stderr)
        raise
