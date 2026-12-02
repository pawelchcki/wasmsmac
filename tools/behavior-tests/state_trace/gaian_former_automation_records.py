#!/usr/bin/env python3
"""Bind independent two-run original automation records to their full suite."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations, write_json
from protocol import ProtocolError, fingerprint, probe_request


CASES = Path(__file__).with_name('cases') / 'gaian-former-automation.json'


def partitions(suite):
    cases = suite['cases']
    return [dict(suite, cases=cases[start:start + 2]) for start in range(0, len(cases), 2)]


def prepare(directory, suite):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    for index, part in enumerate(partitions(suite), 1):
        path = directory / f'split-{index}'
        path.mkdir(mode=0o700)
        write_json(path / 'cases.json', part, overwrite=False)


def combine(suite, records):
    observations = []
    parts = partitions(suite)
    if len(records) != len(parts):
        raise ProtocolError('Each declared automation partition requires one reference record')
    reference = records[0]['reference']
    for part, record in zip(parts, records, strict=True):
        validate_observations(record, part)
        if record['reference'] != reference or record['repeat'] != 2:
            raise ProtocolError('The automation partitions require the same exact original runtime and two runs each')
        observations.extend(record['observations'])
    output = {'version': 1, 'suite_sha256': fingerprint(probe_request(suite)),
              'captured_at': max(record['captured_at'] for record in records), 'repeat': 2,
              'reference': reference, 'observations': observations}
    validate_observations(output, suite)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('split', 'combine'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if args.action == 'split':
        prepare(args.directory, suite)
    else:
        paths = [args.directory / f'split-{index}' / 'observations.json'
                 for index in range(1, len(partitions(suite)) + 1)]
        record = combine(suite, [read_json(path) for path in paths])
        write_json(args.directory / 'observations.json', record, overwrite=False)


if __name__ == '__main__':
    main()
