#!/usr/bin/env python3
"""Record the original University Secrets research, bonus award and notice."""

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
from state_trace import ai_morgan_research_award_original as archive
from state_trace import ai_rival_expansion_stock_original as stock
from state_trace import ai_rival_former_original as former
from state_trace import ai_rival_research_round_original as framing
from state_trace import ai_technology_original as technology
from state_trace import ai_university_bonus_contract as contract
from state_trace import ai_university_social_completion_original as spatial
from state_trace import diplomacy_live_original as diplomacy, original, world_locations_original as locations
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.save_load_locations_original import bounds, text
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_university_bonus_win.py')


def fingerprint():
    digest = hashlib.sha256((former.fingerprint() + framing.fingerprint() + stock.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
                 Path(spatial.__file__), Path(diplomacy.__file__), Path(contract.census.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class BonusDriver(former.FormerDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def native_names(driver):
    memory = original.NativeMemory(driver)
    try:
        return {str(tech): memory.text(memory.image_word(technology.TECH_DEFINITIONS + tech * technology.TECH_STRIDE + 4))
                for tech in contract.TECH_IDS}
    finally:
        memory.close()


def notice_frame(image):
    color = (73, 108, 61)
    tops = [y for y in range(245, 267) if sum(image.getpixel((x, y)) == color for x in range(168, 856)) > 600]
    if len(tops) != 1:
        raise VisionError('Original Secrets notice top rail is ambiguous')
    top = tops[0]
    cols = [x for x in range(168, 856) if image.getpixel((x, top)) == color]
    if cols != list(range(cols[0], cols[-1] + 1)):
        raise VisionError('Original Secrets notice top rail has an unexpected break')
    left, right = cols[0] - 1, cols[-1] + 1
    ends = [next((y for y in range(top + 1, 565) if image.getpixel((x, y)) != color), None)
            for x in (left, right)]
    if ends[0] is None or ends[0] != ends[1] or ends[0] < 400:
        raise VisionError('Original Secrets notice has inconsistent side rails')
    return [left, top, right + 1, ends[0]]


def notice_paint(image, vision):
    if image.size != (1024, 768):
        raise VisionError('Original Secrets notice requires the unscaled viewport')
    blue = (92, 124, 188)
    glyph = spatial.bloom.glyph
    elements = {
        'notice-panel': {'label': 'Secrets notice', 'bounds': notice_frame(image), 'measurement': 'painted-frame'},
        'title': glyph(image, vision, 'SECRETS OF THE HUMAN BRAIN', (175, 259, 849, 284), blue),
        'ok': {'label': 'OK', 'bounds': bounds(image, (175, 340, 848, 363), {(103, 91, 181), (28, 80, 99)}),
               'measurement': 'painted-control'},
        'ok-label': glyph(image, vision, 'OK', (490, 344, 528, 359), (0, 0, 0)),
    }
    for key, label, prefix, ending, box in (
        ('discovery-line', 'Discovery announcement', 'UNIVERSITY RESEARCHERS HAVE DISCOVERED', 'THE DISCOVERY HAS',
         (177, 289, 848, 311)),
        ('bonus-line', 'Research bonus description', 'STIMULATED A BURST OF', 'UNIVERSITY RESEARCH.',
         (177, 310, 848, 330)),
    ):
        observed = text(image, box, blue, vision.vision)
        if not observed.startswith(prefix) or not observed.endswith(ending):
            raise VisionError('Original Secrets notice lost an identifying text line')
        elements[key] = {'label': label, 'bounds': bounds(image, box, {blue}), 'measurement': 'glyph-pixels'}
    left, top, right, bottom = elements['ok']['bounds']
    x, y = contract.OK_CLICK
    if not (left <= x < right and top <= y < bottom):
        raise VisionError('Original Secrets notice OK click escaped the measured control')
    return spatial.rendering.viewport(elements)


class BonusVision(stock.ColonyVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.baseline = None
        self.notice = None

    def close_known_prompt(self, driver, image):
        try:
            self.require_text(image, (175, 257, 846, 286), 'SECRETS OF THE HUMAN BRAIN')
        except VisionError:
            return super().close_known_prompt(driver, image)
        if self.baseline is None or self.notice is not None:
            raise ProtocolError('Original University bonus showed an unexpected or repeated notice')
        frame = self.directory / 'secrets-notice.png'
        image.save(frame)
        paint = notice_paint(image.convert('RGB'), self)
        raw = original.native(driver)
        world = stock.colony_state(driver, raw)
        tiles = locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
        relationships = diplomacy.native_diplomacy(driver)
        if stock.colony_state(driver, original.native(driver)) != world:
            raise ProtocolError('Original Secrets live world changed while its notice was open')
        events = driver.events.read_text(encoding='utf-8')
        prefix = [json.loads(line) for line in events.splitlines()]
        if prefix[:2] != [{'kind': 'started'}, {'kind': 'ready'}]:
            raise ProtocolError('Original Secrets notice has no matching armed native observer')
        frame.with_suffix('.native.json').write_text(json.dumps(raw, indent=2) + '\n')
        frame.with_suffix('.private.jsonl').write_text(events)
        world.update(terrain=contract.census.terrain(self.baseline, tiles), native_entity_locations=spatial.locations(world, tiles),
                     native_diplomacy=relationships, presentation=paint,
                     notice_execution={'native_event_prefix': [row['kind'] for row in prefix[2:]]})
        self.notice = world
        driver.click(*contract.OK_CLICK)
        return True


def read_prefix(case_input):
    reference, old, points = archive.read_archive(contract.PREFIX_RECORD, stock.CASES, stock.fingerprint())
    actions = old['input']['actions'][:27]
    fixture = dict(old['input']['fixture'], profile=contract.PROFILE)
    checkpoints = [dict(id=label, after_action=action) for label, action in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=checkpoints):
        raise ProtocolError('Original University bonus changed a frozen stock input or action')
    available = {action['id'] for action in actions}
    return reference, {row['id']: row['state'] for row in points if row['after_action'] in available}


def capture(args, case, directory):
    reference, expected = read_prefix(case['input'])
    with ExitStack() as close:
        setup_vision = original.base.FactionVision()
        vision = BonusVision(directory)
        close.callback(setup_vision.vision.close)
        close.callback(vision.vision.close)
        driver = BonusDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original University bonus changed its frozen map or executable')
        raw = original.setup(driver, setup_vision, vision, directory, case['input']['fixture']['reference_rng_seed'])
        turn = 1
        points = []
        for action in case['input']['actions']:
            label = action['id']
            if action['kind'] == 'hold-human-and-end-turn':
                if turn == contract.FIRST:
                    stock.prepare_round(driver, vision, directory, label)
                    original.timing.hold_units(driver)
                    stock.opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(contract.OWNER_SLOT)
                turn += 1
                raw = stock.advance_round(driver, vision, directory, label, turn)
            world = stock.colony_state(driver, raw)
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if label in expected and world != expected[label]:
                raise ProtocolError(f'Original University bonus changed the frozen {label} stock world')
            if label == 'year-2127':
                if vision.notice is None:
                    raise ProtocolError('Original University award had no observed notice')
                points.append(dict(id='secrets-notice', after_action=label, state=vision.notice))
            if label in ('year-2126', 'year-2127'):
                vision.baseline = framing.read_map(driver, vision, directory / f'{label}.png', raw, world, vision.baseline)
                points.append(dict(id=label, after_action=label, state=world))
                (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        names = native_names(driver)
        events = driver.finish()
        points[-1]['state']['university_research_bonus'] = contract.normalize([p['state'] for p in points], events, names)
        output = {'checkpoints': points}
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        validate_reference_output(output, case['input'])
        reference = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256,
                         prefix_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return reference, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original University bonus case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Original University bonus artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original University bonus recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original University bonus capture failed: {error}', file=sys.stderr)
        raise
