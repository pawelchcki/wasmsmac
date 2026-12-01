#!/usr/bin/env python3
"""Measure an original worker reassignment between two cities sharing one map tile."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

from PIL import ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_base_decisions_win as base_addresses
from state_trace import workshop_t1070_dome_overlap_original as blocked
from ui import workshop_tooltips_original as tooltips
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-transfer.json'
DOCUMENT = HERE / 'workshop-t1070-dome-transfer-contract.md'
OVERLAP = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-overlap.json'
TURN, CITY, OAK, TILE = blocked.TURN, blocked.CITY, blocked.OAK, blocked.TILE
dome, workforce, original, grew, paint = blocked.dome, blocked.workforce, blocked.original, blocked.grew, blocked.paint
prior, replay, campaign, require = blocked.prior, blocked.replay, blocked.campaign, blocked.require
CITIES = ((CITY, 'capital', blocked.SITE, blocked.BIT), (OAK, 'oak', blocked.OAK_SITE, blocked.OAK_BIT))
PHASES = ('capital-before', 'oak-before', 'oak-after-release', 'capital-before-assignment', 'capital-after-assignment')
RESOURCE_TEXT = (
    ('042-028', '002-002', '+014', '+000', '4'),
    ('027-024', '003-001', '+003', '+002', '12'),
    ('024-024', '003-001', '+000', '+002', '15'),
    ('042-028', '002-002', '+014', '+000', '4'),
    ('045-028', '002-002', '+017', '+000', '2'),
)
TIPS = {
    'oak-before': ('next-city', (633, 570, 858, 584), 'SHOWS NEXT BASE (IN ALPHABETICAL ORDER)'),
    'capital-before-assignment': ('previous-city', (155, 570, 403, 584), 'SHOWS PREVIOUS BASE (IN ALPHABETICAL ORDER)'),
}
ARROWS = (
    ('previous-city', 'Previous City', (266, 583, 292, 622)),
    ('next-city', 'Next City', (732, 583, 759, 622)),
)


def fingerprint():
    digest = sha256(blocked.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, OVERLAP):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(blocked.CASES)
    case, = suite['cases']
    require(spec == {'overlap_case': case['id'], 'overlap_archive_sha256': campaign.digest(OVERLAP),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': blocked.SITE, 'oak_tile': blocked.OAK_SITE, 'shared_tile': TILE,
                     'ordinary_turn_advances': 0}, 'Original transfer scenario differs from the accepted protected source')
    archive = read_json(OVERLAP)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == blocked.fingerprint(),
            'Original transfer scenario requires the exact recorded overlap adapter')
    overlap = validate_observations(archive, suite)[case['id']]
    source, session, queue, prefix, _ = blocked.sources(folder, case['input'])
    return source, session, queue, prefix, overlap['trace'][0]


def bilateral_state(driver, world, active):
    live = world['native']
    width = live['map']['width']
    views = {}
    with closing(original.NativeMemory(driver)) as memory:
        offsets = grew.read_tile_offsets(memory)
        slot = memory.image_word(base_addresses.CURRENT_BASE_ID)
        pointer = memory.image_word(base_addresses.CURRENT_BASE_POINTER)
        require((slot, pointer) == (active, memory.address(grew.BASE_TABLE + grew.BASE_STRIDE * active)),
                'Original native city selection does not match the exposed city')
        for city, identity, site, bit in CITIES:
            record, = (row for row in live['bases'] if row['runtime_id'] == city)
            queue, = (row for row in world['queues'] if row['base_slot'] == city)
            address = grew.BASE_TABLE + grew.BASE_STRIDE * city
            resources = grew.contract.decode_base(memory.read(memory.address(address), grew.BASE_STRIDE))
            require((record['owner'], record['x'], record['y'], record['population'], record['worked_mask'], record['specialists']) ==
                    (resources['owner'], *site, resources['population'], resources['mask'], resources['specialists']) and
                    (resources['x'], resources['y']) == tuple(site), 'Original independent worker/resource read differs')
            dx, dy = offsets[bit]
            tile = [(record['x'] + dx) % width, record['y'] + dy]
            require(tile == TILE, 'Original shared tile differs across city resource radii')
            views[identity] = {'base': record, 'queue': queue, 'resources': resources, 'tile_xy': tile,
                               'mask_bit': bit, 'worked': bool(record['worked_mask'] & (1 << bit)),
                               'tile_viewport_point': [workforce.CENTER[0] + dx * 48, workforce.CENTER[1] + dy * 24]}
    baseline = {**live, 'units': [{key: value for key, value in unit.items() if key != 'home_base_id'} for unit in live['units']]}
    require(original.native(driver) == baseline, 'Original world changed during the independent city sample')
    return views


def reference_click(driver, vision, row, control, xy, tile=None):
    index = driver.message_sequence
    click = dome.click_object(driver, row['locations']['elements'], control, xy)
    receipt = read_json(vision.path / f'control-message-{index}.json')
    target = receipt['target']
    require((receipt['ok'], receipt['point'], receipt['messages'], target['origin'], target['title']) ==
            (True, xy, [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"), 'Original shared tile route input receipt differs')
    row['input'] = {**click, 'messages': receipt['messages'], 'window_title': target['title']}
    if tile is not None:
        row['input'].update(tile_xy=tile['tile_xy'], mask_bit=tile['mask_bit'])


def city_view(image, vision, phase, slot, before_image):
    is_capital = slot == CITY
    title = 'CHILDREN OF EARTH' if is_capital else 'RESPLENDENT OAK'
    alternate = None if is_capital else 'RESPLENUENT OAK'
    view = [dome.glyph(image, vision, 'city-title', (328, 584, 695, 617), (16, 228, 0), title, alternate=alternate)]
    expected_tip = TIPS.get(phase)
    frames = list(tooltips.tooltip_frames(image, before_image))
    expected_frames = [expected_tip[1]] if expected_tip else []
    if frames != expected_frames:
        raise VisionError('Original city arrow tooltip has not settled')
    for identity, label, scope in ARROWS:
        highlighted = expected_tip is not None and expected_tip[0] == identity
        ink = (120, 164, 212) if highlighted else (103, 91, 181)
        view.append(paint.element(identity, 'button', label, paint.bounds(image, scope, {ink}), 'painted-arrow',
                                  'city-title', highlighted=highlighted))
    if expected_tip:
        control, frame, text = expected_tip
        entries = tooltips.tooltip_elements(image, vision.vision, frame, {}, control)
        if entries[0]['label'] != text:
            raise VisionError('Original city arrow tooltip text differs')
        view.extend(entries)
    panel = paint.bounds(image, workforce.RESOURCE_MAP_SCOPE, {(49, 78, 44), (35, 59, 34)})
    require(panel == blocked.PANEL, 'Original transfer resource map moved')
    view.extend((
        paint.element('resource-map', 'panel', 'City resource map', panel, 'painted-frame'),
        paint.element('citizen-strip', 'panel', 'Citizens',
                      paint.bounds(image, (260, 620, 702, 689), {(49, 78, 44), (35, 59, 34)}), 'painted-frame'),
    ))
    color = (176, 212, 235) if is_capital else (232, 212, 140)
    fields = (
        ('nutrient-intake', (451, 329, 513, 345), (116, 156, 56)),
        ('mineral-intake', (450, 350, 525, 367), (144, 184, 228)),
        ('nutrient-surplus', (723, 329, 770, 345), (184, 192, 96)),
        ('mineral-surplus', (723, 351, 757, 367), color),
        ('psych-output', (686, 487, 706, 500), (116, 192, 160)),
    )
    resources = {}
    for (identity, area, ink), label in zip(fields, RESOURCE_TEXT[PHASES.index(phase)], strict=True):
        # The source rendering of the final 7 can lose its stroke in compact OCR.
        alternative = '+01?' if label == '+017' else None
        view.append(dome.glyph(image, vision, identity, area, ink, label, compact=True, alternate=alternative))
        resources[identity] = label
    if is_capital:
        view.extend((
            dome.glyph(image, vision, 'project-name', (10, 638, 138, 656), (235, 235, 235), 'HABITATION DOME'),
            dome.glyph(image, vision, 'project-estimate', (28, 726, 121, 743), (68, 100, 160), 'NO MINERALS'),
        ))
    else:
        view.extend((
            dome.glyph(image, vision, 'project-name', (10, 638, 138, 656), (235, 235, 235), 'STOCKPILE'),
            dome.glyph(image, vision, 'project-name-continuation', (10, 655, 138, 670), (235, 235, 235), 'ENERGY'),
        ))
    return view, {'visible_city': slot, 'painted_resources': resources}


def changed_art(vision, first, second, area, expect, kind, city, capture_on):
    before, after = (replay.screenshot(vision.path / f"{row['id']}.png", vision).crop(area) for row in (first, second))
    rectangle = ImageChops.difference(before, after).getbbox()
    require(rectangle is not None, 'Original transfer did not change the local resource tile paint')
    measured = [number + offset for number, offset in zip(rectangle, (*area[:2], *area[:2]), strict=True)]
    require(measured == expect, 'Original transfer tile pixel change differs')
    tile = capture_on['workforce'][city]
    label = 'Worked tile resource marker' if kind == 'resource-marker' else 'Tile paint change after Oak release'
    capture_on['locations']['elements'].append(paint.element(f'{city}-{kind}', 'image', label, measured,
                                                             'paired-painted-difference', 'resource-map', map_xy=tile['tile_xy']))


def branch_route(driver, vision, accepted, baseline):
    try:
        dome.route(driver, vision)
    except workforce.QueueReady:
        pass
    else:
        raise ProtocolError('Original queued Dome checkpoint did not open')
    established = accepted['trace'][:5]
    require(vision.trace[:-1] == established[:-1] and
            vision.trace[-1] == {key: value for key, value in established[-1].items() if key != 'input'} and
            all(vision.worlds[row['world']] == accepted['worlds'][row['world']] for row in vision.trace),
            'Original shared worker scenario did not repeat the accepted Dome queue')

    before_image = replay.screenshot(vision.path / 'dome-queued.png', vision)

    def point(phase, slot):
        row = vision.observe(driver, phase, lambda image: city_view(image, vision, phase, slot, before_image))
        world = vision.worlds[row['world']]
        row['workforce'] = bilateral_state(driver, world, slot)
        campaign.write_json(vision.path / f'{phase}.private.json', {'state': world, 'observation': row})
        return row

    def guard(row, workers, expected_points):
        require(tuple(row['workforce'][name]['worked'] for name in ('capital', 'oak')) == workers and
                tuple(row['workforce'][name]['tile_viewport_point'] for name in ('capital', 'oak')) == expected_points,
                'Original shared tile work assignment or measured viewport points differ')

    points = ([656, 173], [464, 173])
    start = point('capital-before', CITY)
    guard(start, (False, True), points)
    reference_click(driver, vision, start, 'next-city', [744, 601])
    oak_before = point('oak-before', OAK)
    guard(oak_before, (False, True), points)
    reference_click(driver, vision, oak_before, 'resource-map', points[1], oak_before['workforce']['oak'])
    oak_released = point('oak-after-release', OAK)
    guard(oak_released, (False, False), points)
    reference_click(driver, vision, oak_released, 'previous-city', [280, 601])
    capital_ready = point('capital-before-assignment', CITY)
    guard(capital_ready, (False, False), points)
    reference_click(driver, vision, capital_ready, 'resource-map', points[0], capital_ready['workforce']['capital'])
    capital_after = point('capital-after-assignment', CITY)
    guard(capital_after, (True, False), points)
    changed_art(vision, oak_before, oak_released, (414, 151, 511, 198), [457, 160, 484, 187],
                'resource-marker', 'oak', oak_before)
    changed_art(vision, start, capital_ready, (607, 147, 705, 198), [610, 151, 704, 198],
                'available-tile-change', 'capital', capital_ready)
    changed_art(vision, capital_ready, capital_after, (607, 150, 704, 198), [649, 160, 676, 187],
                'resource-marker', 'capital', capital_after)
    return [start, oak_before, oak_released, capital_ready, capital_after]


def verify(trace, worlds, baseline):
    start, opened, released, returned, assigned = trace
    require(tuple(row['id'] for row in trace) == PHASES and
            tuple(row['visible_city'] for row in trace) == (CITY, OAK, OAK, CITY, CITY),
            'Original transfer phases or city selection differ')
    require(start['world'] == opened['world'] == baseline['world'] and released['world'] == returned['world'] and len(worlds) == 3,
            'Original city arrows changed the typed world')
    first = start['workforce']
    for name, base, resources in (('capital', 'capital', 'native_resources'), ('oak', 'oak', 'oak_resources')):
        require((first[name]['base'], first[name]['resources']) == (baseline[base], baseline[resources]),
                'Original initial work and resource records differ from the accepted blocked attempt')
    expected = {
        'capital': {**first['capital'], 'worked': True,
                    'base': {**first['capital']['base'], 'worked_mask': 24575, 'workers': 13, 'specialists': 1, 'doctor_codes': [1]},
                    'resources': {**first['capital']['resources'], 'mask': 24575, 'specialists': 1, 'nutrient_intake': 45,
                                  'nutrient_intake_2': 45, 'nutrient_surplus': 17, 'psych_total': 2}},
        'oak': {**first['oak'], 'worked': False,
                'base': {**first['oak']['base'], 'worked_mask': 319, 'workers': 6, 'specialists': 6,
                         'doctor_codes': [3, 1, 1, 1, 1, 1]},
                'resources': {**first['oak']['resources'], 'mask': 319, 'specialists': 6, 'nutrient_intake': 24,
                              'nutrient_intake_2': 24, 'nutrient_surplus': 0, 'psych_total': 15}},
    }
    phase_work = (first, first, {**first, 'oak': expected['oak']}, {**first, 'oak': expected['oak']}, expected)
    initial = worlds[start['world']]
    for row, work in zip(trace, phase_work, strict=True):
        matching = {city['base']['runtime_id']: city['base'] for city in work.values()}
        want = {**initial, 'native': {**initial['native'], 'bases': [
            matching.get(base['runtime_id'], base) for base in initial['native']['bases']]}}
        require(row['workforce'] == work and worlds[row['world']] == want and
                (row['native_turn'], row['modal'], row['all_faction_energy'], row['camera']) ==
                (TURN, 0, start['all_faction_energy'], start['camera']),
                'Original worker reassignment changed unrelated native fields or camera')
    return {'tile_xy': TILE, 'before_owner_city': OAK, 'released_owner_city': None, 'assigned_owner_city': CITY,
            'capital_minerals': 0, 'capital_mineral_surplus': 0, 'oak_minerals': 1, 'oak_mineral_surplus': 2,
            'native_modal': 0, 'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-overlap-next').exists(),
            'The older original Dome checkout is visible')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), workforce.WorkforceVision(directory)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = dome.verify_wine_mapping(driver, source, prefix)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = dome.load_read_only(driver, vision, directory, source)
        require(loaded == accepted['load'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        trace = branch_route(driver, vision, accepted, baseline)
        worlds = {row['world']: vision.worlds[row['world']] for row in trace}
        outcome = verify(trace, worlds, baseline)
        require(isolation == accepted['isolation'] == dome.verify_wine_mapping(driver, source, prefix)
                and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'replayed_queue_checkpoints': [row['id'] for row in accepted['trace'][:5]],
                  'trace': trace, 'worlds': worlds, 'outcome': outcome}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared original TRACE1070 overlapping worker tile case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original TRACE1070 artifacts require owner-only permissions')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original TRACE1070 worker transfer adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 worker transfer failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
