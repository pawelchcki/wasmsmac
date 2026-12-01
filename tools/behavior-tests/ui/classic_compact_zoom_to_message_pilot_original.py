#!/usr/bin/env python3
"""Measure Classic Zoom to Message through the verified compact popup fixture."""

import argparse
from hashlib import sha256
from pathlib import Path
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_compact_message_actions_pilot_original as actions


CASES = Path(__file__).with_name('cases') / 'classic-compact-zoom-to-message-pilot.json'


def caption_bands(paint):
    captions = paint['build_lines']
    if not captions:
        return None
    bands = {}
    for key, caption in captions.items():
        a, b, c, d = caption['bounds']
        matches = [row for row in paint['status_rows']
                   if row['bounds'][0] <= a < c <= row['bounds'][2]
                   and row['bounds'][1] <= b < d <= row['bounds'][3]]
        if len(matches) != 1:
            return None
        bands[key] = {'bounds': matches[0]['bounds'], 'glyph_sha256': matches[0]['glyph_sha256']}
    return bands


def caption_comparison(baseline, paint):
    match = baseline['build_lines'] is not None and paint['build_lines'] == baseline['build_lines']
    before, after = caption_bands(baseline), caption_bands(paint)
    return {
        'verified_build_lines': paint['build_lines'],
        'matches_baseline_text_and_bounds': match,
        'matching_caption_band_paint': before == after if before is not None and after is not None else None,
    }


def summarize(record):
    trace = {step['id']: step for step in record['trace']}
    if trace['action-result']['chosen_row']['label'] != 'ZOOM TO MESSAGE':
        raise ProtocolError('Original Zoom to Message did not bind the requested row')
    baseline = trace['before-buttons']['paint']
    results = {}
    for phase in ('action-result', 'city-ok-result', 'verify-with-M'):
        if phase not in trace:
            continue
        step = trace[phase]
        result = {'surface': step['paint']['surface'],
                  'camera_changed_from_popup': step['camera'] != trace['build-caption-click']['camera']}
        if result['surface'] == 'map':
            result['caption'] = caption_comparison(baseline, step['paint']['map'])
        results[phase] = result
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic Zoom to Message case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-zoom-to-message-', dir=args.artifacts))
    metadata, record = actions.capture(args, folder, case['input'])
    record['observed_comparison'] = summarize(record)
    sources = (Path(__file__), CASES, Path(actions.__file__), Path(actions.prefix.__file__), actions.prefix.CASES,
               Path(actions.city.__file__), Path(actions.terrain.__file__))
    adapter = sha256(actions.build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': record}])


if __name__ == '__main__':
    main()
