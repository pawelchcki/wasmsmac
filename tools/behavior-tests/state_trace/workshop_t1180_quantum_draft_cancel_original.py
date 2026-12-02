#!/usr/bin/env python3
"""Select Quantum on the original Trance working draft, cancel, and reopen."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_quantum_reactor_original as prior
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-quantum-draft-cancel'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
BASE_CASE = prior.CASEFILES[1180]
BASE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-quantum-reactor-1180.json'
original, campaign, paint, require = prior.original, prior.campaign, prior.paint, prior.require
dome, protected, stock = prior.dome, prior.protected, prior.stock
BASE_PHASES = ('loaded-map', 'workshop-default-draft', 'fission-trance', 'fission-picker')
SIZE = prior.SIZE
INITIAL = prior.expected_draft(74, 1, 8, 1, 3)
FISSION = prior.expected_draft(72, 0, 0, 0, 1, 262144)
QUANTUM = prior.expected_draft(74, 0, 0, 0, 3, 262144)
DEFAULT = {'name': 'SHARD SPEEDER', 'status': 'DESIGNING NEW UNIT (SLOT #11)', 'cost': 40,
           'reactor': 'QUANTUM CHAMBER', 'draft': True}
TRANCE = {'name': 'TRANCE SCOUT INFANTRY', 'status': 'EXAMINING PREVIOUS DESIGN', 'cost': 8,
          'reactor': 'FISSION PLANT', 'draft': False}
WORKING = {'status': 'NEW DESIGN BASED ON OLD', 'cost': 48,
           'reactor': 'QUANTUM CHAMBER', 'draft': False}
DATA = (371, 268, 430, 403)


def fingerprint():
    digest = sha256(prior.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, BASE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, archive = read_json(BASE_CASE), read_json(BASE_ARCHIVE)
    case, = suite['cases']
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == prior.fingerprint() and
            (case['id'], campaign.digest(BASE_ARCHIVE), case['input']['save']['sha256']) ==
            (spec['replayed_workshop_case'], spec['replayed_archive_sha256'], spec['source_save_sha256']),
            'Original Quantum draft requires the pinned repeat-backed Workshop prefix')
    return case['input'], validate_observations(archive, suite)[case['id']]


def preview_readouts(image, vision, reactor):
    prefix = '1-1T-1' if reactor == 1 else '1-1T-1*3'
    ink = stock.WORKSHOP_TEXT
    view = image.load()
    x1, y1, x2, y2 = DATA
    rows = (y for y in range(y1, y2) if any(view[x, y] == ink for x in range(x1, x2)))
    bands = []
    for _, groups in groupby(enumerate(rows), lambda item: item[1] - item[0]):
        ys = [y for _, y in groups]
        bands.append([ys[0], ys[-1] + 1])
    want = [[273, 282], [288, 297], [303, 312], [318, 327], [333, 342], [348, 357], [363, 372]]
    if bands != want:
        raise VisionError(f'Original preview DATA row bands differ: {bands}')
    elements = []
    fields = (
        ('land-movement', (248, 246, 344, 259), 'LAND 1', 'chassis'),
        ('data-title', (371, 268, 430, 284), 'DATA', 'workshop'),
        ('data-chassis', (371, 313, 430, 328), 'C:1', 'workshop'),
        ('data-reactor', (371, 328, 430, 344), f'R:{reactor}', 'workshop'),
        ('data-ability-1', (371, 344, 430, 358), 'SP1:T', 'workshop'),
        ('data-ability-2', (371, 358, 430, 373), 'SP2: -', 'workshop'),
        ('stats-summary', (412, 421, 611, 443), f'{prefix} TRANCE', 'workshop'),
        ('trance-caption', (680, 318, 775, 333), 'HYPNOTIC TRANCE:', 'ability-1'),
    )
    for identity, area, expected, parent in fields:
        text, box = prior.fusion.COMPONENT.read_ink(image, area, ink, vision.vision)
        if text != expected:
            raise VisionError(f'Original preview {identity} glyphs differ: {text}')
        elements.append(paint.element(identity, 'text', text, box, 'glyph-pixels', parent))
    for identity, area in (('data-weapon', (371, 284, 430, 299)), ('data-armor', (371, 299, 430, 313))):
        elements.append(paint.element(identity, 'text', None, paint.bounds(image, area, {ink}), 'glyph-pixels', 'workshop'))
    return {'land_movement': 1, 'data_chassis': 'C:1', 'data_reactor': f'R:{reactor}',
            'stats_summary': f'{prefix} TRANCE', 'capacity_text_in_data': False,
            'locations': prior.prior.location_set(elements)}


def route(driver, vision, baseline):
    def map_view(image, _):
        rows, _ = prior.probe.map_paint(image, vision, 3281)
        ink = (16, 228, 0)
        for identity, area, name in (('capital-label', (468, 328, 584, 343), 'Children of Earth'),
                                     ('oak-label', (663, 328, 789, 344), 'Resplendent Oak')):
            rows.append(paint.element(identity, 'text', name, paint.bounds(image, area, {ink}), 'glyph-pixels'))
        camera = dome.former.free.source.rover.map_camera.camera(driver)
        width = vision.sealed['native']['map']['width']
        sites = {'capital': prior.CAPITAL, 'oak': prior.OAK}
        return rows, {'camera': camera, 'city_projection': {
            key: {'tile_xy': tile, 'tile_viewport_point': dome.known.flight.projection(tile, camera, width)}
            for key, tile in sites.items()}}

    def card(name, draft, spec, readouts=False):
        def measure(image, observed):
            if draft == QUANTUM:
                region = (369, 204, 655, 226)
                title, box = prior.fusion.COMPONENT.read_ink(image, region, stock.WORKSHOP_TEXT, vision.vision)
                if title not in vision.spec['working_preview_titles']:
                    raise VisionError(f'Original Quantum working preview title differs: {title}')
                elements, fields = prior.workshop(driver, image, vision, observed, {**spec, 'name': title})
                elements = [element for element in elements if element['id'] != 'preview-name']
                del fields['preview']['name']
                fields['preview']['title_varies_between_captures'] = True
                campaign.write_json(vision.path / f'{name}-title.private.json', {
                    'size': SIZE, 'title': title, 'bounds': box, 'draft': observed,
                    'frame_sha256': campaign.digest(vision.path / f'{name}.png'),
                })
            else:
                elements, fields = prior.workshop(driver, image, vision, observed, spec)
            if readouts:
                fields['preview_readouts'] = preview_readouts(image, vision, observed['reactor_id'])
            return elements, fields
        return vision.read_point(driver, name, 1, measure, draft)

    def picker(name, draft):
        return vision.read_point(driver, name, 2, lambda im, observed: prior.picker(im, vision.vision, observed), draft)

    def select_trance(row):
        target, = (r['id'] for r in row['roster'] if r['label'] == '9. TRANCE')
        prior.attach_click(driver, row, target)

    map_before = vision.read_point(driver, 'loaded-map', 0, map_view)
    prior.attach_key(driver, map_before, 'design-workshop', 'u')
    start = card('workshop-default-draft', INITIAL, DEFAULT)
    select_trance(start)
    selected = card('fission-trance', FISSION, TRANCE, True)
    prior.attach_click(driver, selected, 'reactor')
    before = picker('fission-picker', FISSION)
    for row, expected in zip((map_before, start, selected, before), baseline['trace'][:4], strict=True):
        require(row['id'] in BASE_PHASES and {k: row[k] for k in expected if k != 'input'} ==
                {k: value for k, value in expected.items() if k != 'input'}, 'Original Quantum draft prefix differs from its accepted capture')
    option, = (row for row in before['reactor_options'] if row['reactor_id'] == 3)
    require(option == {'reactor_id': 3, 'label': 'QUANTUM CHAMBER', 'power': 3, 'selected': False,
                       'highlighted': False, 'available': True}, 'Original Quantum control is not available on the old Fission design')
    prior.attach_click(driver, before, 'reactor-3')
    changed = card('quantum-working-draft', QUANTUM, WORKING, True)
    prior.attach_click(driver, changed, 'reactor')
    focused = picker('quantum-picker-refocused', QUANTUM)
    require([r['reactor_id'] for r in focused['reactor_options'] if r['selected'] and r['highlighted']] == [3],
            'Original Quantum draft picker did not focus the selected component')
    prior.attach_key(driver, focused, 'dismiss-reactor-picker', 'Escape')
    dismissed = card('quantum-picker-dismissed', QUANTUM, {**WORKING, 'status': DEFAULT['status']}, True)
    require([[item['column'] for item in row['roster'] if item['selected']] for row in (changed, dismissed)] == [[2], [5]],
            'Original working draft roster focus did not move to the empty slot after picker dismissal')
    prior.attach_click(driver, dismissed, 'cancel')
    away = vision.read_point(driver, 'cancelled-map', 0, map_view)
    prior.attach_key(driver, away, 'design-workshop', 'u')
    reopened = card('workshop-reopened', INITIAL, DEFAULT)
    select_trance(reopened)
    restored = card('fission-trance-reopened', FISSION, TRANCE, True)
    prior.attach_click(driver, restored, 'cancel')
    vision.read_point(driver, 'returned-map', 0, map_view)


def capture(args, spec, directory):
    source_spec, baseline = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(directory, {**source_spec, 'recon_view_flags': [197, 197], 'working_preview_titles': spec['working_preview_titles']}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, source_spec)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        require(loaded == baseline['load'] and isolation == baseline['isolation'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        route(driver, vision, baseline)
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        first = vision.worlds['loaded-map']['prototype_registry']
        last = vision.worlds['returned-map']['prototype_registry']
        require(first == last and len({row['native_world_sha256'] for row in vision.trace}) == 1 and
                all(entry['slot'] != QUANTUM['slot'] for entry in first), 'Original Cancel left a committed registry or world change')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace, 'replayed_checkpoints': list(BASE_PHASES),
                  'registered_recipes': prior.source_recipes(vision.worlds['returned-map']),
                  'working_draft_slot_remained_unregistered': QUANTUM['slot']}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 Quantum draft case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original Quantum draft artifacts require owner-only permissions')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original Quantum draft source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 Quantum draft capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
