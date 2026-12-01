#!/usr/bin/env python3
"""Measure an original capital resource-map click on a tile worked by a neighboring city."""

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
from state_trace import workshop_t1070_dome_workforce_original as workforce
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-overlap.json'
DOCUMENT = HERE / 'workshop-t1070-dome-overlap-contract.md'
WORKFORCE = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-workforce.json'
TURN, CITY, SITE, SIZE = dome.TURN, dome.CITY, dome.SITE, dome.SIZE
OAK, OAK_SITE = 39, [4, 38]
BIT, OAK_BIT, TILE, POINT = 14, 7, [3, 37], [656, 173]
INK = {(193, 142, 117)}
PANEL = [315, 98, 709, 298]
OVERLAPS = (
    (14, 7, [3, 37], [656, 173], (607, 148, 705, 198), [612, 152, 703, 197]),
    (15, 5, [3, 39], [656, 221], (607, 198, 705, 246), [612, 200, 703, 245]),
)
original, prior, replay, campaign, paint = dome.original, dome.prior, dome.replay, dome.campaign, dome.paint
require = dome.require


def fingerprint():
    digest = sha256(workforce.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, WORKFORCE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(workforce.CASES)
    case, = suite['cases']
    require(spec == {'workforce_case': case['id'], 'workforce_archive_sha256': campaign.digest(WORKFORCE),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': SITE, 'oak_tile': OAK_SITE, 'overlap_tile': TILE, 'ordinary_turn_advances': 0},
            'Original overlap scenario differs from the accepted protected source')
    record = read_json(WORKFORCE)
    require(record['repeat'] == 2 and record['reference']['adapter_sha256'] == workforce.fingerprint(),
            'Original overlap scenario requires the exact recorded workforce adapter')
    accepted = validate_observations(record, suite)[case['id']]
    source, session, queue, prefix = workforce.sources(folder, case['input'])
    return source, session, queue, prefix, accepted['trace'][0]


def observe_oak(driver, world, radius):
    raw = world['native']
    oak, = (row for row in raw['bases'] if row['runtime_id'] == OAK)
    queue, = (row for row in world['queues'] if row['base_slot'] == OAK)
    with closing(original.NativeMemory(driver)) as memory:
        offsets = grew.read_tile_offsets(memory)
        address = grew.BASE_TABLE + grew.BASE_STRIDE * OAK
        resources = grew.contract.decode_base(memory.read(memory.address(address), grew.BASE_STRIDE))
    require((oak['owner'], oak['x'], oak['y'], oak['population'], oak['worked_mask'], oak['specialists']) ==
            (resources['owner'], *OAK_SITE, resources['population'], resources['mask'], resources['specialists'])
            and (resources['x'], resources['y']) == tuple(OAK_SITE),
            'Original independent worker read disagrees with settled Oak city')
    overlaps = []
    for bit, oak_bit, xy, point, _, _ in OVERLAPS:
        dx, dy = offsets[oak_bit]
        native_xy = [(oak['x'] + dx) % raw['map']['width'], oak['y'] + dy]
        tile = radius[bit]
        owned = bool(oak['worked_mask'] & (1 << oak_bit))
        require(native_xy == xy and owned and
                (tile['tile_xy'], tile['tile_viewport_point'], tile['worked'], tile['other_working_city']) == (xy, point, False, OAK),
                'Original overlap does not match both live city offsets and worker masks')
        overlaps.append({'tile_xy': native_xy, 'tile_viewport_point': point, 'capital_mask_bit': bit,
                         'capital_worked': tile['worked'], 'oak_mask_bit': oak_bit, 'oak_worked': owned})
    return {'oak': oak, 'oak_queue': queue, 'oak_resources': resources, 'overlaps': overlaps}


def city_view(image, vision, doctor_art):
    items, extra = workforce.city_view(image, vision, 'overlap', doctor_art)
    panel, = (row for row in items if row['id'] == 'resource-map')
    require(panel['bounds'] == PANEL, 'Original resource map moved')
    for bit, _, xy, _, scope, bounds in OVERLAPS:
        measured = paint.bounds(image, scope, INK)
        require(measured == bounds, 'Original visible overlay outline moved')
        items.append(paint.element(f'overlap-tile-{bit}-outline', 'image', 'Overlapping tile outline', measured,
                                   'painted-outline-pixels', 'resource-map', map_xy=xy))
    return items, extra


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
            'Original overlapping tile case did not independently repeat the accepted queue')
    queued = replay.screenshot(vision.path / 'dome-queued.png', vision)
    doctor_art = queued.crop((625, 636, 640, 658))

    def point(phase):
        row = vision.observe(driver, phase, lambda image: city_view(image, vision, doctor_art))
        world = vision.worlds[row['world']]
        row['native_resources'], row['radius'] = workforce.native_tiles(driver, world, row['capital'])
        row.update(observe_oak(driver, world, row['radius']))
        require(row['native_resources'] == baseline['native_resources'] and row['radius'] == baseline['radius'],
                'Original capital resource fields differ from the accepted workforce baseline')
        campaign.write_json(vision.path / f'{phase}.private.json', {'state': world, 'observation': row})
        return row

    before = point('overlap-before')
    index = driver.message_sequence
    click = dome.click_object(driver, before['locations']['elements'], 'resource-map', POINT)
    receipt = read_json(vision.path / f'control-message-{index}.json')
    target = receipt['target']
    require((receipt['ok'], receipt['point'], receipt['messages'], target['origin'], target['title']) ==
            (True, POINT, [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"), 'Original overlap input receipt differs')
    before['input'] = {**click, 'tile_xy': TILE, 'mask_bit': BIT, 'messages': receipt['messages'],
                       'window_origin': target['origin'], 'window_title': target['title']}
    after = point('overlap-after')
    pictures = [replay.screenshot(vision.path / f"{row['id']}.png", vision).crop(tuple(PANEL)) for row in (before, after)]
    require(ImageChops.difference(*pictures).getbbox() is None, 'Original resource-map pixels changed after overlap click')
    return [before, after]


def verify(trace, worlds, baseline):
    before, after = trace
    require(after == {**{key: value for key, value in before.items() if key != 'input'}, 'id': 'overlap-after'},
            'Original overlapping worker click changed settled measured state')
    require(before['world'] == baseline['world'] and list(worlds) == [before['world']],
            'Original overlapping worker click changed the complete typed world')
    require((before['capital']['worked_mask'], before['capital']['workers'], before['capital']['specialists'],
             before['oak']['worked_mask'], before['oak']['workers'], before['oak']['specialists']) == (8191, 12, 2, 447, 7, 5),
            'Original overlapping worker mask or workforce differs')
    require((before['queue']['project'], before['queue']['minerals'], before['native_resources']['mineral_surplus'],
             before['oak_queue']['project'], before['oak_queue']['minerals'], before['oak_resources']['mineral_surplus']) ==
            (-25, 0, 0, -69, 1, 2), 'Original overlapping workforce mineral or production source differs')
    return {'tile_xy': TILE, 'capital_slot': CITY, 'oak_slot': OAK, 'capital_worked': False, 'oak_worked': True,
            'resource_map_pixels_equal': True, 'native_modal': 0, 'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-dome-queue-worktree').exists(),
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
    require(fingerprint() == before, 'Original TRACE1070 overlap adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 overlap failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
