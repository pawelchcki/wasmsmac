#!/usr/bin/env python3
"""Observe an original land Former's Terraform Up quote with zero energy."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t950_condenser_original as branch
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-land-raise-shortfall.json'
DOCUMENT = HERE / 'workshop-t950-land-raise-shortfall-contract.md'
soil, stock, original, prior = branch.soil, branch.stock, branch.original, branch.prior
replay, campaign, paint, city, glyph = branch.replay, branch.campaign, branch.paint, branch.city, branch.glyph
SITE, SIZE, PREFIX_COUNT = soil.SITE, soil.SIZE, branch.PREFIX_COUNT
TURN, COST, RESERVE = 956, 4, 0
RAISE = 'TERRAFORM UP (6 TURNS)'


def fingerprint():
    digest = sha256(soil.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, branch.SOIL_ARCHIVE, Path(branch.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(directory, spec):
    suite = read_json(soil.CASES)
    case, = suite['cases']
    if (spec['soil_case'], spec['soil_archive_sha256'], spec['source_save_sha256'], spec['shared_field_checkpoints'],
        spec['work_tile'], spec['native_turn'], spec['gaian_reserve'], spec['quoted_raise_cost']) != (
            case['id'], campaign.digest(branch.SOIL_ARCHIVE), case['input']['source_save_sha256'], PREFIX_COUNT,
            SITE, TURN, RESERVE, COST):
        raise ProtocolError('Original TRACE950 land raise differs from the accepted branch source')
    archive = read_json(branch.SOIL_ARCHIVE)
    if archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != soil.fingerprint():
        raise ProtocolError('Original TRACE950 land raise requires the repeat-backed original source')
    private, birth = soil.sources(directory, case['input'])
    return private, birth, validate_observations(archive, suite)[case['id']]


def actor_hud(image, vision):
    ink = stock.earlier.probe.UNIT_INK
    labels = (('unit-name', (12, 638, 138, 655), 'SUPER FORMERS'), ('unit-stats', (12, 654, 138, 669), '(0-1-1, SUPER)'),
              ('unit-home', (12, 668, 138, 682), 'RESPLENDENT OAK'), ('unit-moves', (12, 682, 138, 696), 'MOVES: 1'),
              ('unit-orders', (12, 695, 138, 709), 'NO ORDERS'), ('tile-elevation', (144, 621, 239, 637), 'ELEV: 244M'),
              ('tile-terrain', (144, 637, 239, 651), 'FLAT & ARID'), ('tile-nutrient', (144, 651, 239, 666), 'NUTRIENT BONUS'),
              ('tile-improvement', (144, 666, 240, 680), 'FARM'))
    return [glyph(image, vision, identity, area, ink, label, alternate=label.replace(')', '}')) for identity, area, label in labels]


def quote(image, vision):
    frame_color = stock.preset.spatial.FRAME_GREEN
    runs = stock.special.NESTED.runs
    top = list(runs(range(250, 773), lambda x: image.getpixel((x, 255)) == frame_color, (480, 523)))
    if top != [(262, 762)]:
        raise VisionError('Original TRACE950 Raise quote top stroke differs')
    left, right = top[0]
    sides = [list(runs(range(256, 566), lambda y: image.getpixel((x, y)) == frame_color, (240, 310))) for x in (left - 1, right)]
    if sides != [[(256, 546)], [(256, 546)]]:
        raise VisionError('Original TRACE950 Raise quote side strokes differ')
    filled = stock.preset.spatial.CONTROL_FILL
    choice_bands = list(runs(range(337, 546), lambda y: image.getpixel((744, y)) in filled, (10, 25)))
    if choice_bands != [(342, 362)]:
        raise VisionError('Original TRACE950 zero-reserve Raise quote has a different choice layout')
    outline = [left - 1, 255, right + 1, sides[0][0][1]]
    control = 'raise-quote'
    items = [paint.element(control, 'dialog', 'Planetary Ecologist', outline, 'painted-top-and-side-strokes', clipped=True),
             paint.element('quote-heading', 'panel', 'Planetary Ecologist',
                           paint.bounds(image, (266, 259, 756, 284), {stock.special.OUTLINE}), 'painted-frame', control),
             paint.element('quote-body', 'panel', 'Raise Terrain quote',
                           paint.bounds(image, (265, 281, 757, 336), {stock.special.OUTLINE}), 'painted-frame', control),
             glyph(image, vision, 'quote-title', (418, 260, 608, 280), stock.special.BLUE, 'PLANETARY ECOLOGIST', 'quote-heading'),
             glyph(image, vision, 'cost-and-reserve', (270, 288, 748, 309), stock.special.BLUE,
                   'IT WILL COST 4 CREDITS TO THIS AREA; OUR CURRENT RESERVES ARE 0', 'quote-body'),
             glyph(image, vision, 'raise-emphasis', (421, 290, 475, 308), (132, 192, 200), 'RAISE', 'quote-body'),
             glyph(image, vision, 'reserve-currency', (269, 310, 371, 331), stock.special.BLUE, 'CREDITS.', 'quote-body')]
    items.extend(city.control(image, vision, 'ok', 'OK', (269, 338, 752, 365), (481, 343, 541, 358), parent=control))
    return [*items, *actor_hud(image, vision)], {'quote': {'cost': COST, 'reserve': RESERVE, 'observed_controls': ['ok']}}


def terrain(vision, point):
    path = vision.directory / f"{point['id']}.private.json"
    receipt = read_json(path)
    raw = receipt['state']
    project = stock.hover.baseline.prior_case.flight.projection
    point['terrain_area'] = [{**soil.sensor.tile_state(raw, xy),
                              'tile_viewport_point': project(xy, point['camera'], raw['native']['map']['width'])} for xy in branch.AREA]
    receipt['observation'] = point
    campaign.write_json(path, receipt)
    return point


def route(driver, vision, reader, birth, baseline):
    def returned(image):
        items, _ = stock.map_view(image, vision, TURN + 2100, True)
        return [*items, *stock.preset.artillery.menu_button(image, vision.vision), *actor_hud(image, vision)], {}

    def observe(phase, painter, modal):
        return terrain(vision, soil.observe(driver, vision, phase, painter, TURN, modal=modal))

    current = terrain(vision, branch.shared_route(driver, vision, reader, birth, baseline))
    control, = (row for row in current['locations']['elements'] if row['id'] == 'terrain-18')
    if (control['label'], control['enabled'], control['bounds'], current['all_faction_energy']['player:1']) != (
            RAISE, True, [140, 361, 491, 381], RESERVE):
        raise ProtocolError('Original TRACE950 Terraform Up control or zero reserve differs')
    first = len(vision.trace) - 1
    branch.click(driver, current, 'terrain-18', (254, 371))
    current = observe('raise-without-reserve', lambda image: quote(image, vision), modal=1)
    branch.click(driver, current, 'ok', (511, 351))
    observe('returned-without-raise', returned, modal=0)
    return vision.trace[first:]


def verify(trace):
    before, offer, after = trace
    world = before['world']
    if offer['world'] != world or after['world'] != {**world, 'diplomacy': {**world['diplomacy'], 'modal': 0}}:
        raise ProtocolError('Original TRACE950 land raise quote and acknowledgement changed the native world')
    worker = before['worker']
    if ((worker['runtime_id'], worker['order_code'], worker['movement_spent'], worker['work'], before['work_site_viewport_point']) !=
            (395, 0, 0, 0, [576, 288]) or world['selection'] != {'mode': 1, 'selected_native_slot': 395}):
        raise ProtocolError('Original TRACE950 land raise worker is not the selected, ready Super Formers')
    for point in (offer, after):
        fields = ('worker', 'work_tile', 'work_site_viewport_point', 'terrain_area', 'all_faction_energy', 'oak', 'oak_native_minerals')
        if any(point[field] != before[field] for field in fields):
            raise ProtocolError('Original TRACE950 land raise changed the actor, treasury or measured terrain')
    return {'tile': SITE, 'work_site_viewport_point': after['work_site_viewport_point'], 'viewport_size': SIZE,
            'quoted_cost': COST, 'quoted_reserve': RESERVE, 'observed_controls': ['ok'], 'retained_worker': worker}


def capture(args, spec, directory):
    (save, session, primary), birth, baseline = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 land raise replay')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = stock.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader = soil.menus.glyphs.IngameMenuVision()
        cleanup.callback(reader.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 stock runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE950 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE950 has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        expected = spec['source_save_sha256']
        replay.private_source(copied, expected)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain_map = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain_map).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain_map)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, stock.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != birth['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, reader, birth, baseline)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = stock.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        if {**comparison, 'tiles_exact': observed['world_tiles'] == primary['world_tiles']} != birth['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        outcome = verify(trace)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'replayed_birth_checkpoints': [row['id'] for row in birth['trace']],
                  'replayed_field_checkpoints': [row['id'] for row in baseline['trace'][:PREFIX_COUNT]],
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=expected, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE950 land raise case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 land raise adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 land raise failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
