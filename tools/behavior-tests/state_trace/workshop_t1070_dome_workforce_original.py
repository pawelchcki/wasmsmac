#!/usr/bin/env python3
"""Measure a real original Dome city worker relocation at zero mineral surplus."""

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
from state_trace import ai_city_growth_original as grew
from state_trace import workshop_t1070_dome_queue_original as dome
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-workforce.json'
DOCUMENT = HERE / 'workshop-t1070-dome-workforce-contract.md'
QUEUE = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-queue.json'
TURN, CITY, SITE, SIZE = dome.TURN, dome.CITY, dome.SITE, dome.SIZE
CENTER = (512, 197)
RELEASE, ASSIGN = 1, 16
RELEASE_TILE, ASSIGN_TILE = [1, 37], [1, 41]
RELEASE_POINT, ASSIGN_POINT = [560, 173], [560, 269]
RESOURCE_MAP_SCOPE = (313, 93, 712, 298)
original, prior, replay, campaign, paint, glyph = dome.original, dome.prior, dome.replay, dome.campaign, dome.paint, dome.glyph
require = dome.require


def fingerprint():
    digest = sha256((dome.fingerprint() + grew.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, QUEUE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(dome.CASES)
    case, = suite['cases']
    require((spec['queue_case'], spec['queue_archive_sha256'], spec['source_save_sha256'], spec['source_native_turn'],
             spec['capital_tile'], spec['release_tile'], spec['assign_tile'], spec['ordinary_turn_advances']) == (
                 case['id'], campaign.digest(QUEUE), case['input']['save']['sha256'], TURN, SITE, RELEASE_TILE, ASSIGN_TILE, 0),
            'Original worker scenario differs from the accepted protected Dome prefix')
    record = read_json(QUEUE)
    require(record['repeat'] == 2 and record['reference']['adapter_sha256'] == dome.fingerprint(),
            'Original worker scenario requires the exact recorded Dome adapter')
    accepted = validate_observations(record, suite)[case['id']]
    source, session, _ = dome.sources(folder, case['input'])
    return source, session, accepted, case['input']


class QueueReady(Exception):
    """Stop the accepted queue route at its verified city checkpoint."""


class WorkforceVision(dome.DomeVision):
    def observe(self, driver, phase, painter, turn=TURN, modal=0):
        point = super().observe(driver, phase, painter, turn, modal)
        if phase == 'dome-queued':
            raise QueueReady
        return point


def native_tiles(driver, world, subject):
    with closing(original.NativeMemory(driver)) as memory:
        offsets = grew.read_tile_offsets(memory)
        address = grew.BASE_TABLE + grew.BASE_STRIDE * CITY
        resources = grew.contract.decode_base(memory.read(memory.address(address), grew.BASE_STRIDE))
    require(len(offsets) == 21 and len(set(offsets)) == 21 and offsets[0] == (0, 0),
            'Original city work-radius offsets differ')
    require((resources['owner'], resources['x'], resources['y'], resources['population'], resources['mask'], resources['specialists'])
            == (1, *SITE, subject['population'], subject['worked_mask'], subject['specialists']),
            'Original independent worker read disagrees with settled all-player city')
    native = world['native']
    width = native['map']['width']
    tile_by_xy = {tuple(row[1:3]): row for row in world['world_tiles']['tiles']}
    other_bases = [base for base in native['bases'] if base['owner'] == 1 and base['runtime_id'] != CITY]
    other_working = {((base['x'] + dx) % width, base['y'] + dy): base['runtime_id']
                     for base in other_bases for bit, (dx, dy) in enumerate(offsets) if base['worked_mask'] & (1 << bit)}
    radius = []
    for bit, (dx, dy) in enumerate(offsets):
        xy = ((subject['x'] + dx) % width, subject['y'] + dy)
        record = tile_by_xy[xy]
        radius.append({'mask_bit': bit, 'tile_xy': list(xy), 'native_offset': [dx, dy],
                       'tile_viewport_point': [CENTER[0] + dx * 48, CENTER[1] + dy * 24],
                       'worked': bool(subject['worked_mask'] & (1 << bit)), 'other_working_city': other_working.get(xy),
                       'terrain_items': record[9], 'terrain_climate': record[3]})
    initial_census = {**native, 'units': [{key: value for key, value in unit.items() if key != 'home_base_id'}
                                           for unit in native['units']]}
    require(original.native(driver) == initial_census, 'Original workforce state changed during its independent typed read')
    return resources, radius


def doctor_portraits(image, doctor_art, count):
    y0, y1 = 636, 658
    width = doctor_art.size[0]
    starts = [x - 8 for x in range(275, 669)
              if ImageChops.difference(doctor_art, image.crop((x, y0, x + width, y1))).getbbox() is None]
    if len(starts) != count:
        raise VisionError('Original Doctor portrait strip differs from the observed native count')
    return [paint.element(f'doctor-{i + 1}', 'image', 'Doctor',
                          paint.bounds(image, (start, 627, end, 677), {(235, 235, 216), (235, 235, 228)}),
                          'painted-portrait-frame', 'citizen-strip')
            for i, (start, end) in enumerate(zip(starts, [*starts[1:], 684], strict=True))]


def city_view(image, vision, phase, doctor_art):
    items, production = dome.city_view(image, vision, True)
    released = phase == 'worker-released'
    intake, surplus, psych, growth = (39, 11, 6, 5) if released else (42, 14, 4, 4)
    colors = {(49, 78, 44), (35, 59, 34)}
    items.extend((
        paint.element('resource-map', 'panel', 'City resource map', paint.bounds(image, RESOURCE_MAP_SCOPE, colors), 'painted-frame'),
        paint.element('citizen-strip', 'panel', 'Citizens', paint.bounds(image, (260, 620, 702, 689), colors), 'painted-frame'),
        glyph(image, vision, 'nutrient-intake', (451, 331, 512, 344), (116, 156, 56),
              f'{intake:03} - 028', alternate=f'{intake:03}-028'),
        glyph(image, vision, 'nutrient-surplus', (723, 329, 770, 345), (184, 192, 96), f'+{surplus:03}'),
    ))
    psych_area = (697, 488, 707, 500)
    psych_ink = (116, 192, 160)
    if paint.text(image, psych_area, psych_ink, vision.vision, compact=True) != str(psych):
        raise VisionError('Original city Psych output changed outside its measured response')
    items.append(paint.element('psych-output', 'text', str(psych), paint.bounds(image, psych_area, {psych_ink}), 'glyph-pixels'))
    growth_area = (198, 227, 290, 245)
    growth_ink = (68, 100, 160)
    if paint.text(image, growth_area, growth_ink, vision.vision, compact=True).replace(' ', '') != f'GROWTH:{growth}TURNS':
        raise VisionError('Original city growth estimate differs')
    items.append(paint.element('growth-estimate', 'text', f'GROWTH: {growth} TURNS',
                               paint.bounds(image, growth_area, {growth_ink}), 'glyph-pixels'))
    items.extend(doctor_portraits(image, doctor_art, 3 if released else 2))
    return items, {**production, 'painted_workforce_resources': {'nutrient_intake': intake, 'nutrient_surplus': surplus,
                                                                'psych_output': psych, 'growth_turns': growth}}


def measure_worker_overlay(vision, previous, current, expected, bit):
    before, after = (replay.screenshot(vision.path / f"{row['id']}.png", vision) for row in (previous, current))
    area = (520, 151, 603, 197) if bit == RELEASE else (520, 244, 603, 295)
    changed = ImageChops.difference(before, after).crop(area).getbbox()
    if changed is None:
        raise ProtocolError('Original workforce click has no painted resource-token difference')
    measured = [number + offset for number, offset in zip(changed, (*area[:2], *area[:2]), strict=True)]
    require(measured == expected, 'Original workforce resource-token rectangle differs')
    visible = previous if bit == RELEASE else current
    tile = visible['radius'][bit]
    visible['locations']['elements'].append(paint.element(
        f'tile-{bit}-resource-marker', 'image', 'Worked tile resource marker', measured, 'paired-painted-difference', 'resource-map',
        selected=tile['worked'], map_xy=tile['tile_xy']))


def branch_route(driver, vision, accepted):
    try:
        dome.route(driver, vision)
    except QueueReady:
        pass
    else:
        raise ProtocolError('Original queued Dome checkpoint did not open')
    established = accepted['trace'][:5]
    require(vision.trace[:-1] == established[:-1] and
            vision.trace[-1] == {key: value for key, value in established[-1].items() if key != 'input'} and
            all(vision.worlds[row['world']] == accepted['worlds'][row['world']] for row in vision.trace),
            'Original Dome workforce did not independently repeat the accepted queue')
    doctor_art = replay.screenshot(vision.path / 'dome-queued.png', vision).crop((625, 636, 640, 658))
    first = len(vision.trace)

    def point(phase):
        row = vision.observe(driver, phase, lambda image: city_view(image, vision, phase, doctor_art))
        row['native_resources'], row['radius'] = native_tiles(driver, vision.worlds[row['world']], row['capital'])
        receipt = read_json(vision.path / f'{phase}.private.json')
        receipt['observation'] = row
        campaign.write_json(vision.path / f'{phase}.private.json', receipt)
        return row

    def choose(row, bit, xy, viewport, worked):
        native = row['radius'][bit]
        expected = (bit, xy, viewport, worked, None)
        require(tuple(native[key] for key in ('mask_bit', 'tile_xy', 'tile_viewport_point', 'worked', 'other_working_city')) == expected,
                'Original clicked working tile does not match the city projection/eligibility')
        receipt = dome.click_object(driver, row['locations']['elements'], 'resource-map', viewport)
        row['input'] = {**receipt, 'tile_xy': xy, 'mask_bit': bit}

    before = point('workforce-before')
    choose(before, RELEASE, RELEASE_TILE, RELEASE_POINT, True)
    released = point('worker-released')
    choose(released, ASSIGN, ASSIGN_TILE, ASSIGN_POINT, False)
    assigned = point('worker-assigned')
    measure_worker_overlay(vision, before, released, [553, 160, 580, 187], RELEASE)
    measure_worker_overlay(vision, released, assigned, [553, 256, 580, 283], ASSIGN)
    return vision.trace[first:]


def verify(trace, worlds):
    before, released, assigned = trace
    source = worlds[before['world']]
    base = before['capital']
    require([row['id'] for row in trace] == ['workforce-before', 'worker-released', 'worker-assigned'],
            'Original workforce route differs')
    require(before['queue'] == {'base_slot': CITY, 'owner': 1, 'tile': SITE, 'project': -25, 'waiting': [], 'minerals': 0},
            'Original source no-mineral Dome project differs')
    labels = [(8191, 12, 2, 42, 14, 4), (8189, 11, 3, 39, 11, 6), (73725, 12, 2, 42, 14, 4)]
    for row, (mask, workers, specialists, foods, surplus, psych) in zip(trace, labels, strict=True):
        expected_base = {**base, 'worked_mask': mask, 'workers': workers, 'specialists': specialists,
                         'doctor_codes': [1] * specialists}
        expected_world = {**source, 'native': {**source['native'], 'bases': [
            expected_base if city['runtime_id'] == CITY else city for city in source['native']['bases']]}}
        resources = row['native_resources']
        require((row['native_turn'], row['modal'], row['queue'], row['capital'], worlds[row['world']]) ==
                (TURN, 0, before['queue'], expected_base, expected_world) and
                row['all_faction_energy'] == before['all_faction_energy'], 'Original same-year workforce changed unrelated world fields')
        require(row['capital_readback'] == before['capital_readback'] and
                tuple(resources[key] for key in ('population', 'mask', 'specialists', 'nutrients_stored', 'minerals_stored',
                       'nutrient_intake', 'nutrient_surplus', 'psych_total', 'mineral_intake', 'mineral_intake_2', 'mineral_surplus'))
                == (14, mask, specialists, 66, 0, foods, surplus, psych, 2, 2, 0),
                'Original work allocation mineral, workforce or nutrient result differs')
        require(resources == {**before['native_resources'], 'mask': mask, 'specialists': specialists, 'nutrient_intake': foods,
                              'nutrient_intake_2': foods, 'nutrient_surplus': surplus, 'psych_total': psych},
                'Original city resources changed outside the measured allocation fields')
        require(len(row['radius']) == 21 and all(
            {key: value for key, value in tile.items() if key != 'worked'} ==
            {key: value for key, value in before['radius'][i].items() if key != 'worked'}
            and tile['worked'] == bool(mask & (1 << i)) for i, tile in enumerate(row['radius'])),
                'Original city radius locations or work flags differ')
    return {'native_city_slot': CITY, 'tile': SITE, 'released_tile': RELEASE_TILE, 'assigned_tile': ASSIGN_TILE,
            'active_project': -25, 'mineral_surplus_after_assignment': 0, 'minerals_stored_after_assignment': 0,
            'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-dome-queue-worktree').exists(),
            'The older original Dome checkout is visible')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), WorkforceVision(directory)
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
        trace = branch_route(driver, vision, accepted)
        worlds = {row['world']: vision.worlds[row['world']] for row in trace}
        outcome = verify(trace, worlds)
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
    require(request == probe_request(read_json(CASES)), 'Undeclared original TRACE1070 work allocation case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original TRACE1070 artifacts require owner-only permissions')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original TRACE1070 work allocation adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 workforce failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
