#!/usr/bin/env python3
"""Measure Classic Former activation after already verified original automation prefixes."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import classic_former_automation_original as base

CASES = Path(__file__).with_name('cases') / 'classic-former-activation.json'
FUNGUS = 'AUTOMATIC FUNGUS REMOVAL'


def fingerprint():
    digest = sha256(base.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class Activation(base.Route):
    def paint(self, image, state, year, layer):
        if layer in ('cancel-default', 'cancel-focused'):
            if not state['modal']:
                raise ProtocolError('Original Classic cancellation is missing its native modal flag')
            point = base.animation.cancel_paint(image, self.vision, int(layer == 'cancel-focused'))
            point['locations'].update(space=base.CROSS.spatial.VIEWPORT_SPACE, size=list(image.size))
            return point
        return super().paint(image, state, year, layer)

    def verify_pure_choice(self, before, showed):
        for key in ('world', 'worker', 'energy', 'tile_census_sha256', 'selection', 'camera'):
            if showed[key] != before[key]:
                raise ProtocolError(f'Original Classic cancellation control changed {key} before confirmation')

    def attempt_activation(self, before):
        worker = before['worker']
        year = before['mission_year']
        if before['selection'] != [0, -1] or not worker['state_word'] & 0x200:
            raise ProtocolError('Original Classic activation requires the observed automated Former with no active unit')
        if self.command == FUNGUS and (worker['order'], worker['work']) != (14, 6):
            raise ProtocolError('Original Classic fungus cancellation requires the observed six units of work')
        base.fixture.raw_key(self.driver, 'a')
        action = {'key': 'a'}
        if self.command == FUNGUS:
            dialog = self.observe('activation-warning', year, action, 'cancel-default')
            self.verify_pure_choice(before, dialog)
            action = self.click(dialog, 'cancel-orders', [310, 392])
            focused = self.observe('cancel-focused', year, action, 'cancel-focused')
            self.verify_pure_choice(before, focused)
            confirmed = self.observe('cancelled', year, self.click(focused, 'ok', [510, 444]))
            if confirmed['worker']['order'] or confirmed['selection'] != [1, worker['slot']]:
                raise ProtocolError('Original Classic did not activate the observed Former after Cancel Orders')
            self.verify_unchanged_others(before, confirmed)
            return 'removal-progress-then-cancelled'
        after = self.observe('activate-key', year, action)
        self.verify_unchanged_others(before, after)
        if after['selection'] == [1, worker['slot']] and not after['worker']['state_word'] & 0x200:
            return 'activated-after-improvement'
        if after['selection'] == before['selection'] and after['worker'] == worker:
            return 'no-activation-at-sampled-cursor'
        raise ProtocolError('Unexpected original Classic activation scope')

    def verify_unchanged_others(self, before, after):
        for key in ('energy', 'tile_census_sha256', 'camera'):
            if before[key] != after[key]:
                raise ProtocolError(f'Original Classic activation changed {key}')
        slot = before['worker']['slot']
        expected = before['world']
        actual = after['world']
        if {**actual, 'units': [unit for unit in actual['units'] if unit['slot'] != slot]} != {
                **expected, 'units': [unit for unit in expected['units'] if unit['slot'] != slot]}:
            raise ProtocolError('Original Classic activation changed another observed actor or faction')

    def run(self, year):
        super().run(year)
        prefix = self.spec['activation_prefix']
        if len(self.trace) != prefix['prefix_checkpoints'] or hash_value(self.trace) != prefix['prefix_trace_sha256']:
            raise ProtocolError('Fresh Classic activation did not reproduce the entire accepted route')
        return self.attempt_activation(self.trace[-1])


def capture(args, original, folder):
    config = original['input']
    suite = read_json(base.CASES)
    source, = [case for case in suite['cases'] if case['id'] == config['prefix_case']]
    if hash_value(source) != config['prefix_case_sha256']:
        raise ProtocolError('Original Classic activation fixture changed')
    case = {**source, 'algorithm': original['algorithm'],
            'input': {**source['input'], 'activation_prefix': config}}
    with patch.object(base, 'Route', Activation):
        metadata, output = base.capture(args, case, folder)
    count = config['prefix_checkpoints']
    return metadata, {**output, 'matched_prefix_trace_sha256': config['prefix_trace_sha256'],
                      'matched_prefix_checkpoints': count, 'trace': output['trace'][count:]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    accepted = probe_request(read_json(CASES))['cases']
    if not request['cases'] or any(case not in accepted for case in request['cases']):
        raise ProtocolError('Expected only the declared original Classic activation cases')
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Classic activation captures require owner-only storage')
    initial = fingerprint()
    reference, results = None, []
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, output = capture(args, case, folder)
        if reference is not None and metadata != reference:
            raise ProtocolError('Original Classic activation runtime changed between branches')
        reference = metadata
        results.append({'id': case['id'], 'output': output, 'status': 'ok'})
    if initial != fingerprint():
        raise ProtocolError('Original Classic activation sources changed during capture')
    write_response(dict(reference, adapter_sha256=initial), results)


if __name__ == '__main__':
    main()
