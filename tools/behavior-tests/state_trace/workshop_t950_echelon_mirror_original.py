#!/usr/bin/env python3
"""Capture original Super Former Echelon Mirror work from TRACE950."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t950_military_terraforming_original as field
from ui.vision import VisionError

CASES = Path(__file__).resolve().parent / 'cases/workshop-t950-echelon-mirror.json'


def fingerprint():
    digest = sha256(field.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE950 Echelon Mirror case')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    before = fingerprint()
    case, = request['cases']
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = field.capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 Echelon Mirror adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Echelon Mirror capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
