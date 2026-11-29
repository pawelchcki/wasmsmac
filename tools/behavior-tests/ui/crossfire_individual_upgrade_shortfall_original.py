#!/usr/bin/env python3
"""Trace the original compact individual Scout Upgrade with a low reserve."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_individual_upgrade_original as funded
from ui import workshop_individual_upgrade_original as large
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-individual-upgrade-shortfall.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade.json'
COMPACT, PAINT, UPGRADE, QUOTE = funded.COMPACT, funded.PAINT, funded.UPGRADE, funded.QUOTE
ALGORITHM = 'ui.crossfire_individual_upgrade_shortfall.v1'
OMITTED_BONUS = 100


def fingerprint():
    digest = sha256(funded.fingerprint().encode() + large.fingerprint().encode())
    for path in (Path(__file__), CASES, FUNDED):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def references(spec):
    suite = read_json(funded.CASES)
    record = read_json(FUNDED)
    output, = validate_observations(record, suite).values()
    original = suite['cases'][0]['input']
    if (record['repeat'] != 2 or spec['fixture'] != original['fixture']
            or spec['prefix_through'] != original['prefix_through']
            or spec['omitted_opening_energy_bonus'] != OMITTED_BONUS):
        raise ProtocolError('Original compact low-reserve Upgrade needs the matching funded opening')
    opening, prefix, metadata, transcript = funded.references(original)
    if output['matched_prefix'] != [row['id'] for row in prefix]:
        raise ProtocolError('Original compact Upgrade opening traces disagree')
    return opening, prefix, metadata, transcript, record['reference']


def prepare_source(driver, metadata):
    source = large.prepare_source(driver, 0)
    path, = (path for path in (driver.work / 'game').iterdir() if path.name.lower() == 'gaians.txt')
    content = path.read_bytes()
    marker = b'TECH, Physic, TECH, Indust, SOCIAL,'
    funded_marker = b'TECH, Physic, TECH, Indust, ENERGY, 100, SOCIAL,'
    if content.count(marker) != 1:
        raise ProtocolError('Original compact low-reserve source marker differs')
    paired = sha256(content.replace(marker, funded_marker)).hexdigest()
    if dict(source, upgrade_fixture_sha256=paired) != metadata['gaian_source']:
        raise ProtocolError('Original compact low-reserve source differs beyond the omitted bonus')

    maps = driver.work / 'game/maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    terrain = COMPACT.original.base.arid_map()
    (maps / 'PLANET.MP').write_bytes(terrain)
    map_digest = sha256(terrain).hexdigest()
    if map_digest != metadata['map_sha256'] or any(
        driver.metadata[key] != metadata[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')
    ):
        raise ProtocolError('Original compact low-reserve match has a different executable, assets or map')
    return source, map_digest


def prepare_scout(driver, vision, directory, fixture, prefix):
    setup = directory / 'paired-setup'
    setup.mkdir()
    previous = None
    trace = []
    for step, expected in zip(fixture['steps'][:len(prefix)], prefix, strict=True):
        name = step['id']
        funded.compact.perform(driver, step, previous, fixture)
        point = COMPACT.settle(driver, vision, setup / f'{name}.png',
                               lambda image: UPGRADE.checkpoint(driver, image, vision, step, None))
        previous = point['native']
        energy = dict(previous['energy'])
        energy['1'] += OMITTED_BONUS
        if name != expected['id'] or dict(previous, energy=energy) != expected['native']:
            raise ProtocolError(f'Original compact low-reserve opening differs at {name}')
        if name == 'apply':
            trace.append(point)
    return trace, previous


def chooser_paint(image, vision, selection):
    data = funded.chooser_paint(image, vision, selection)
    elements = {row['id']: row for row in data['elements']}
    for index, offer in enumerate(data['offers']):
        name = f'destination-{index}'
        for field in ('name', 'cost'):
            glyph = elements[f'{name}-{field}']
            glyph['ink_rgb'] = list(QUOTE.BLACK_INK)
        band = elements[name]['bounds']
        column = [image.getpixel((579, y)) for y in range(band[1], band[3])]
        elements[name]['fill_rgb'] = [list(color) for color in sorted(set(column) & PAINT.spatial.CONTROL_FILL)]
        offer['id'] = name
    return data


def notice_paint(image, vision, destination, available):
    caption = 'OPERATIONS DIRECTOR'
    frame_ink = {QUOTE.GREEN_OUTLINE}
    text_ink = {QUOTE.TEXT_INK}
    items = [
        element('notice', 'dialog', caption, funded.outline(image), 'painted-outline'),
        element('notice-title-panel', 'panel', 'Heading', bounds(image, (144, 88, 655, 118), frame_ink),
                'painted-frame', 'notice'),
        UPGRADE.glyph(image, vision, 'notice-title', (300, 92, 499, 114), text_ink, 'notice-title-panel', caption),
        element('notice-portrait', 'image', 'Operations Director illustration',
                bounds(image, (144, 117, 350, 241), {QUOTE.PORTRAIT_OUTLINE}), 'painted-frame', 'notice'),
        element('notice-body', 'panel', 'Upgrade price and reserve',
                bounds(image, (350, 117, 654, 205), frame_ink), 'painted-frame', 'notice'),
    ]
    lines = []
    for index, (top, bottom) in enumerate(((121, 140), (140, 157), (157, 174), (174, 192))):
        item = UPGRADE.glyph(image, vision, f'notice-line-{index}', (350, top, 648, bottom),
                             text_ink, 'notice-body')
        item['label'] = item['label'].replace('}', ')')
        lines.append(item['label'])
        items.append(item)
    message = ' '.join(lines)
    match = re.fullmatch(
        r'THIS SCOUT PATROL \(1-1-1\) UNIT COULD BE UPGRADED TO THE (.+) MODEL AT A COST OF (\d+) '
        r'ENERGY CREDITS, BUT WE PRESENTLY HAVE ONLY (\d+) CREDITS IN RESERVE\.', message
    )
    if (match is None or (match[1], int(match[2])) != (destination['label'], destination['cost_energy'])
            or int(match[3]) != available or available >= int(match[2])):
        raise COMPACT.VisionError(f'Original compact individual Upgrade reserve notice differs: {message}')

    palette = PAINT.spatial.CONTROL_FILL
    column = [y for y in range(243, 348) if image.getpixel((620, y)) in palette]
    measured = bounds(image, (149, 248, 650, 278), palette)
    if column != list(range(measured[1], measured[3])):
        raise COMPACT.VisionError('Original compact individual Upgrade reserve notice lacks a single response')
    highlighted = any(image.getpixel((620, y)) in QUOTE.CHOICE_HIGHLIGHT for y in column)
    if highlighted:
        raise COMPACT.VisionError('Original compact individual Upgrade reserve notice painted a response highlight')
    items.extend((
        element('notice-ok', 'button', 'OK', measured, 'painted-control', 'notice', highlighted=highlighted),
        UPGRADE.glyph(image, vision, 'notice-ok-label', (381, 252, 414, 271),
                     {QUOTE.BLACK_INK}, 'notice-ok', 'OK'),
    ))
    return {'elements': items, 'destination': destination['label'], 'cost_energy': int(match[2]),
            'available_energy': int(match[3]), 'responses': ['OK']}


def checkpoint(driver, image, vision, step, baseline, transcript, destination):
    native = UPGRADE.read_native(driver)
    view = step['view']
    modal = int(view != 'map' or step['menu'] == 'action')
    if native['modal_state'] != modal:
        raise COMPACT.VisionError('Waiting for the original compact individual Upgrade surface')
    if native != dict(baseline, modal_state=modal):
        raise ProtocolError('Original low-reserve individual Upgrade altered the observed game state')
    items = funded.map_paint(image, vision, step, native)
    items.extend(funded.paint_menu(image, vision, step['menu'], transcript))
    detail = {}
    if view == 'chooser':
        detail = chooser_paint(image, vision, step['selection'])
    elif view == 'notice':
        detail = notice_paint(image, vision, destination, native['energy']['1'])
    items.extend(detail.pop('elements', ()))
    return {
        'id': step['id'], 'native': native,
        'paint': {'space': PAINT.spatial.VIEWPORT_SPACE, 'size': list(image.size), 'elements': items, **detail},
    }


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, shared, transcript, reference = references(spec)
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact individual Upgrade requires the declared physical viewport')
        if any(shared[key] != reference[key] for key in
               ('gaian_source', 'map_sha256', 'executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original compact individual Upgrade source references disagree')
        source, map_digest = prepare_source(driver, reference)
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        trace, baseline = prepare_scout(driver, vision, directory, fixture, prefix)
        destination = None
        for step in spec['steps']:
            if step.get('action') is not None:
                UPGRADE.perform(driver, step, trace[-1]['native'], fixture)
            previous = trace[-1]['paint']
            if step['view'] == 'notice' and 'offers' in previous:
                destination = previous['offers'][previous['selection']]
            time.sleep(.65)
            funded.compact.park_pointer(driver, fixture)
            point = COMPACT.settle(
                driver, vision, directory / f'{step["id"]}.png',
                lambda image: checkpoint(driver, image, vision, step, baseline, transcript, destination)
            )
            trace.append(point)
        if COMPACT.small.device(driver) != desktop:
            raise ProtocolError('Original low-reserve Upgrade changed the physical viewport')
        metadata = dict(driver.metadata, contract=ALGORITHM, map_sha256=map_digest, gaian_source=source,
                        funded_reference_sha256=sha256(FUNDED.read_bytes()).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'desktop': desktop, 'matched_prefix': [row['id'] for row in prefix], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact individual Upgrade shortfall')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact individual Upgrade shortfall algorithm differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-individual-upgrade-shortfall-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact individual Upgrade shortfall adapter changed during capture')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
