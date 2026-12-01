#!/usr/bin/env python3
"""Record the original Hive's cash offer for Doctrine: Loyalty."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_energy_gift_original as gift
from state_trace import ai_hive_energy_loan_original as loan
from state_trace import ai_hive_gift_pact_original as portrait
from state_trace import ai_hive_loan_followup_original as frozen
from state_trace import ai_hive_research_sale_contract as contract
from state_trace import ai_pirate_combat_original as camera
from state_trace import ai_technology_win as technology
from state_trace import ai_university_social_completion_original as spatial
from state_trace import first_contact_active_original as acquisition
from state_trace import world_locations_original as locations
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


def fingerprint():
    digest = hashlib.sha256((loan.fingerprint() + portrait.fingerprint() + acquisition.fingerprint()
                             + camera.fingerprint() + locations.fingerprint()).encode())
    for path in (SOURCE, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
                 Path(frozen.__file__), Path(technology.__file__), Path(spatial.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def ownership(driver):
    memory = loan.original.NativeMemory(driver)
    try:
        table = memory.read(memory.address(technology.TECH_OWNERS), technology.TECH_COUNT)
        return {'centauri-ecology': table[6], 'doctrine-loyalty': table[43]}
    finally:
        memory.close()


def observe(driver, vision, identities, directory, phase, baseline):
    frame = directory / f'{phase}.png'
    previous, error = None, None
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        native = loan.live.native_diplomacy(driver)
        try:
            with vision.Image.open(frame) as shot:
                image = shot.convert('RGB')
            if image.size != tuple(loan.contract.SIZE):
                raise VisionError('Original Hive sale requires the unscaled Gaian viewport')
            if phase == 'acquisition':
                measured = {'paint': acquisition.acquisition(vision, image)}
            else:
                geometry = loan.hive.read_trees(driver)
                measured = {'native_geometry': geometry, 'paint': paint(image, vision.vision, phase, geometry, native)}
            world = loan.live.opening.opening_state(driver, loan.original.native(driver), identities)
            if (native['modal'], native['session'], native['peer_slot'], native['commlink']) != contract.lifecycle(phase):
                raise VisionError('Original Hive sale changed the measured modal or peer')
            tiles = locations.tiles_at_checkpoint(driver, world['map'])['tiles']
            world.update(diplomacy=native, research_ownership=ownership(driver), sale_view=measured,
                         terrain=contract.census.terrain(baseline if baseline is not None else tiles, tiles),
                         native_entity_locations=spatial.locations(world, tiles), native_camera=camera.camera_position(driver))
            measured.update(space=loan.contract.spatial.VIEWPORT_SPACE, size=list(image.size))
            if world == previous:
                (directory / f'{phase}.tiles.private.json').write_text(json.dumps(tiles) + '\n')
                return world, tiles
            previous = world
        except VisionError as fault:
            previous, error = None, fault
        time.sleep(.25)
    raise ProtocolError(f'Original Hive sale did not settle at {phase}: {error}')


def paint(image, reader, phase, geometry, native):
    if phase == 'returned-to-map':
        return loan.phase_paint(image, reader, phase, geometry, native)
    spec = contract.PRESENTATION[phase]
    native_list = {'count': len(spec['choices']), 'selected': spec['selected']} if spec['choices'] else None
    if geometry['native_list'] != native_list:
        raise VisionError('Original Hive sale choices have not settled at the measured focus')
    result = loan.hive.dialog_paint(image, reader, 'hive-greeting')
    title = loan.prefix.painted_text(image, reader, (420, 111, 607, 129), 'HIVE - NONCOMMITTAL')
    status = loan.prefix.painted_text(image, reader, (340, 620, 424, 636), 'TREATY')
    topics = [portrait.topic_paint(image, reader, (345, y, 850, y + 20), label) for y, label in spec['topics']]
    choices = gift.paint_choices(image, reader, spec['choices'])
    if [row['index'] for row in choices if row['highlighted']] != ([spec['selected']] if spec['choices'] else []):
        raise VisionError('Original Hive sale painted highlight differs from native focus')
    result.update(session='dialog', title=title, status=status, topics=topics, choices=choices)
    return result


def prefix_projection(state):
    world = {key: value for key, value in state.items() if key not in contract.EXTENSIONS}
    world['loan_presentation'] = state['sale_view']
    return world


def capture(args, case, directory, reference, previous):
    contract.check_input(case['input'])
    decision = case['input']['fixture']['reply']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for an independent original Hive sale session')
    with ExitStack() as cleanup:
        driver, vision, identities, initial, map_sha256 = loan.prefix.before_pact(args, directory, cleanup)
        initial['loan_presentation'] = initial.pop('pact_presentation')
        if (initial != previous['initial-known-contact']
                or (driver.metadata['executable_sha256'], map_sha256) != (reference['executable_sha256'], reference['map_sha256'])):
            raise ProtocolError('Original Hive sale changed the frozen known contact, executable or map')
        points, baseline = [], None
        for label in contract.phases(decision):
            if label == 'funds-readback' and decision != 'stock-treasury':
                gift.fund_gift(driver, contract.GRANT)
            for control in contract.INPUTS.get(label, ()):
                loan.prefix.original_key(driver, control)
            world, tiles = observe(driver, vision, identities, directory, label, baseline)
            if baseline is None:
                baseline = tiles
            if label == 'treaty-further-business' and prefix_projection(world) != previous[label]:
                raise ProtocolError('Original Hive sale changed the frozen Treaty checkpoint')
            points.append(dict(id=label, after_action=label, state=world))
            (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        points[-1]['state']['research_sale'] = contract.normalize(points, decision)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        return dict(driver.metadata, map_sha256=map_sha256, ocr_version=vision.vision.version,
                    ocr_model_sha256=vision.vision.model_sha256,
                    prefix_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest()), output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Hive research sale')
    reference, previous = frozen.loan_prefix()
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    rows, common = [], None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory, reference, previous)
        if common is not None and common != metadata:
            raise ProtocolError('Original Hive sale branches used different source assets or runtimes')
        common = metadata
        rows.append({'id': case['id'], 'status': 'ok', 'output': output})
    contract.check_pair(rows)
    if fingerprint() != initial:
        raise ProtocolError('Original Hive sale adapter changed during capture')
    write_response(dict(common, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial), rows)


if __name__ == '__main__':
    main()
