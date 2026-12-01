#!/usr/bin/env python3
"""Observe both original Hive loan decisions and the next ordinary turn."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_energy_loan_original as loan
from state_trace import ai_hive_loan_followup_contract as contract
from state_trace import ai_pirate_combat_original as camera
from state_trace import ai_rival_expansion_stock_original as stock
from state_trace import ai_rival_pods_original as pods
from state_trace import ai_university_social_completion_original as spatial
from state_trace import world_locations_original as locations
from state_trace.schema import ALGORITHM, validate_reference_output


def fingerprint():
    digest = hashlib.sha256((loan.fingerprint() + stock.fingerprint() + locations.fingerprint()
                             + camera.fingerprint()).encode())
    for path in (SOURCE, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
                 Path(pods.__file__), Path(spatial.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def loan_prefix():
    suite, record = read_json(loan.contract.CASES), read_json(contract.PREFIX_RECORD)
    results = validate_observations(record, suite)
    if record['repeat'] != 2 or record['reference']['adapter_sha256'] != loan.fingerprint():
        raise ProtocolError('Original loan follow-up requires the twice-recorded loan offer')
    output, = results.values()
    return record['reference'], {point['id']: point['state'] for point in output['checkpoints']}


def replay(args, directory, cleanup, expected):
    driver, vision, identities, initial, map_sha256 = loan.prefix.before_pact(args, directory, cleanup)
    initial['loan_presentation'] = initial.pop('pact_presentation')
    if initial != expected['initial-known-contact']:
        raise ProtocolError('Original loan follow-up changed the frozen known contact')
    for label in contract.PREFIX_STEPS:
        if label == 'loan-funds-readback':
            loan.fund_lender(driver, loan.contract.GRANT)
        for control in loan.contract.INPUTS.get(label, ()):
            loan.prefix.original_key(driver, control)
        state = loan.observe(driver, vision, identities, directory / f'{label}.png', label)
        if state != expected[label]:
            raise ProtocolError(f'Original loan follow-up changed the frozen prefix at {label}')
    return driver, vision, identities, map_sha256, state


def extend_locations(driver, state, directory, label, baseline=None):
    raw = locations.tiles_at_checkpoint(driver, state['map'])['tiles']
    (directory / f'{label}-tiles.private.json').write_text(json.dumps(raw) + '\n')
    rows = [row[:4] + [None] + row[5:] for row in raw]
    state['terrain'] = contract.census.terrain(rows if baseline is None else baseline, rows)
    state['native_entity_locations'] = spatial.locations(state, raw)
    state['native_camera'] = camera.camera_position(driver)
    return rows


def next_round(driver, directory, cleanup, identities):
    vision = pods.ColonyVision()
    cleanup.callback(vision.vision.close)
    label = contract.SETTLED
    raw = stock.advance_round(driver, vision, directory, label, 2)
    state = loan.live.opening.opening_state(driver, raw, identities)
    state['diplomacy'] = loan.live.native_diplomacy(driver)
    with vision.Image.open(directory / f'{label}.png') as screenshot:
        state['turn_paint'] = camera.paint(screenshot.convert('RGB'), vision, label, 2)
    return state


def capture(args, case, directory, reference, expected):
    contract.check_input(case['input'])
    decision = case['input']['fixture']['requested_outcome']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for an independent original loan session')
    with ExitStack() as cleanup:
        driver, vision, identities, map_sha256, offered = replay(args, directory, cleanup, expected)
        if (driver.metadata['executable_sha256'], map_sha256) != (reference['executable_sha256'], reference['map_sha256']):
            raise ProtocolError('Original loan follow-up changed the frozen release or map')
        points = []
        baseline = extend_locations(driver, offered, directory, 'loan-offered')
        points.append({'id': 'loan-offered', 'after_action': 'loan-offered', 'state': offered})
        selected = 'accept-selected' if decision == 'accept-loan' else 'loan-offered'
        if decision == 'accept-loan':
            loan.prefix.original_key(driver, 'Down')
        for label, measured in (('decision-selected', selected), ('further-business', 'loan-accepted'),
                                ('returned-to-map', 'returned-to-map'), (contract.SETTLED, None)):
            if measured is None:
                state = next_round(driver, directory, cleanup, identities)
            else:
                if label != 'decision-selected':
                    loan.prefix.original_key(driver, 'Return')
                state = loan.observe(driver, vision, identities, directory / f'{label}.png', measured)
                if label == 'decision-selected' or decision == 'accept-loan':
                    archived = {key: value for key, value in expected[measured].items() if key != 'energy_loan'}
                    if state != archived:
                        raise ProtocolError(f'Original loan follow-up changed the frozen acceptance at {label}')
            extend_locations(driver, state, directory, label, baseline)
            points.append({'id': label, 'after_action': label, 'state': state})
            (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        points[-1]['state']['loan_followup'] = contract.normalize(points, decision)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        metadata = dict(driver.metadata, map_sha256=map_sha256, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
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
        raise ProtocolError('Undeclared original Hive loan follow-up')
    reference, expected = loan_prefix()
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    rows, common = [], None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory, reference, expected)
        if common is not None and common != metadata:
            raise ProtocolError('Original loan branches used different source assets or runtimes')
        common = metadata
        rows.append({'id': case['id'], 'status': 'ok', 'output': output})
    contract.check_pair(rows)
    if fingerprint() != initial:
        raise ProtocolError('Original loan follow-up adapter changed during capture')
    write_response(dict(common, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial), rows)


if __name__ == '__main__':
    main()
