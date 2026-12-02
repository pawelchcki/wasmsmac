#!/usr/bin/env python3
"""Measure a distinct fresh Classic Tube To follow-through after an exact original prefix."""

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

CASES = Path(__file__).with_name('cases') / 'classic-former-tube-completion.json'
HOME = [36, 52]
DESTINATION = [39, 53]


def fingerprint():
    digest = sha256(base.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def position(unit):
    return [unit['x'], unit['y']]


def tracked_former(state):
    world = state['world']
    own = [unit for unit in world['units'] if unit['owner'] == 1 and unit['prototype_id'] == 1]
    if len(own) == 1:
        return base_stock_former(state)
    field = [unit for unit in own if unit['slot'] == 1 and unit['home_slot'] == 0
             and position(unit) == DESTINATION]
    newcomer = [unit for unit in own if unit['slot'] != 1 and unit['home_slot'] == 0
                and position(unit) == HOME]
    if len(own) != 2 or len(field) != 1 or len(newcomer) != 1 or world['turn'] < 8:
        raise ProtocolError('Original Classic Tube To no longer has the tracked field Former and home newcomer')
    return field[0]


base_stock_former = base.stock_former


class Continuation(base.Route):
    def advance(self, current, year):
        next_point = super().advance(current, year)
        if year != 2108:
            return next_point
        first = next_point['worker']
        newcomers = [unit for unit in next_point['world']['units'] if unit['owner'] == 1
                     and unit['prototype_id'] == 1 and unit['slot'] != first['slot']]
        if len(newcomers) != 1 or position(first) != DESTINATION or first['order'] != 28:
            raise ProtocolError('Original Classic produced no distinct home Former during the measured Tube route')
        second, = newcomers
        if next_point['selection'] != [1, second['slot']] or (second['order'], second['spent']) != (0, 0):
            raise ProtocolError('Original Classic did not select its new ready home Former')
        base.fixture.raw_key(self.driver, 'h')
        held = self.observe('new-former-held', year, {'key': 'h', 'actor_slot': second['slot']})
        if (held['world']['units'][second['slot']]['order'] != 2
                or held['worker'] != first or held['tile_census_sha256'] != next_point['tile_census_sha256']):
            raise ProtocolError('Original Classic Hold did not preserve the separate Tube To worker and full terrain')
        return held


def capture(args, original, folder):
    config = original['input']
    suite = read_json(base.CASES)
    source, = [case for case in suite['cases'] if case['id'] == config['prefix_case']]
    if hash_value(source) != config['prefix_case_sha256']:
        raise ProtocolError('Original Classic Tube To base fixture changed')
    case = {**source, 'algorithm': original['algorithm'],
            'input': {**source['input'], 'ordinary_years': config['last_year'] - 2102}}
    # Supply the continuation's controlled two-Former reader without changing
    # the exact one-Former source or the original process being observed.
    with patch.object(base, 'stock_former', tracked_former), patch.object(base, 'Route', Continuation):
        metadata, output = base.capture(args, case, folder)
    trace = output['trace']
    count = config['prefix_checkpoints']
    if hash_value(trace[:count]) != config['prefix_trace_sha256']:
        raise ProtocolError('Fresh Classic Tube To does not match the entire earlier accepted trace')
    return metadata, {**output, 'matched_prefix_trace_sha256': config['prefix_trace_sha256'],
                      'matched_prefix_checkpoints': count, 'trace': trace[count:]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Original Classic Tube To extension differs from the declared exact prefix case')
    case, = request['cases']
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Classic Tube To captures require owner-only storage')
    folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError('Original Classic Tube To sources changed during capture')
    write_response(dict(metadata, adapter_sha256=initial),
                   [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
