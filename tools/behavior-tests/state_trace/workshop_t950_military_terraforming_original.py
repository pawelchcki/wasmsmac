#!/usr/bin/env python3
"""Capture original Super Former military improvements from TRACE950."""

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
from state_trace import workshop_t950_condenser_original as field
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-military-terraforming.json'
soil, stock, original, prior = field.soil, field.stock, field.original, field.prior
replay, campaign = field.replay, field.campaign
SITE = field.SITE
BEGIN = field.BEGIN
BIRTH_ARCHIVE_SHA256 = 'ce39b991c1f51b3669baf905bc63a97848e5cc7d3c09b864a716e969ca4f900d'


def fingerprint():
    digest = sha256(field.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, field.SOIL_ARCHIVE, soil.SOURCE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def work_view(image, vision, turn):
    items, _ = stock.map_view(image, vision, turn + 2100, True)
    items.extend(stock.preset.artillery.menu_button(image, vision.vision))
    ink = stock.earlier.probe.UNIT_INK
    for identity, area, label in (
        ('unit-name', (12, 638, 138, 655), 'SUPER FORMERS'),
        ('unit-home', (12, 668, 138, 682), 'RESPLENDENT OAK'),
    ):
        items.append(field.glyph(image, vision, identity, area, ink, label))
    return items, {}


def route(driver, vision, reader, birth, baseline, spec):
    menu = field.shared_route(driver, vision, reader, birth, baseline)
    control, = (element for element in menu['locations']['elements'] if element['id'] == spec['control'])
    if (control['label'], control['enabled']) != (spec['menu_label'], True):
        raise ProtocolError('Original military terrain control differs from the declared choice')
    left, top, right, bottom = control['bounds']
    field.click(driver, menu, spec['control'], ((left + right) // 2, (top + bottom) // 2))
    start = menu['work_tile']['items']
    first = len(vision.trace) - 1
    order = soil.observe(driver, vision, 'issued', lambda image: work_view(image, vision, BEGIN), BEGIN)
    worker = order['worker']
    if not worker['order_code'] or worker['movement_spent'] != 3 or not worker['work']:
        raise ProtocolError('Original military terraform selection did not assign native work')
    previous_items = order['work_tile']['items']
    if previous_items != start:
        raise ProtocolError('Original terrain changed when a multi-turn order was assigned')
    current = order
    for turn, wave in enumerate(field.WAVES, BEGIN):
        field.click(driver, current, 'turn-complete', (890, 583))
        for label in wave:
            pending = soil.observe(driver, vision, f'{turn}-{label}',
                                   lambda image: field.notice(image, vision, label, turn), turn, modal=1)
            if pending['work_tile']['items'] != start:
                raise ProtocolError('Original terrain changed before its settled boundary')
            field.click(driver, pending, 'ok', (511, 432))
        current = soil.observe(driver, vision, f'my{turn + 2101}',
                               lambda image: work_view(image, vision, turn + 1), turn + 1)
        worker = current['worker']
        items = current['work_tile']['items']
        if [worker['x'], worker['y']] != SITE:
            raise ProtocolError('Original military Former left its work tile')
        if worker['order_code'] == 0:
            if worker['work'] or items == start:
                raise ProtocolError('Original military work ended without a completed terrain change')
            return vision.trace[first:], {'tile_xy': SITE, 'tile_viewport_point': current['work_site_viewport_point'],
                                          'items_before': start, 'items_after': items,
                                          'items_xor': start ^ items, 'native_turn': turn + 1,
                                          'ordinary_turn_advances': turn + 1 - BEGIN}
        if items != start or worker['order_code'] != order['worker']['order_code']:
            raise ProtocolError('Original continuing military work changed terrain or native order early')
    raise ProtocolError('Original military work failed to complete within the observed window')


def pinned_reference(case_path, archive_path, expected_sha256):
    if campaign.digest(archive_path) != expected_sha256:
        raise ProtocolError('Original TRACE950 prefix archive differs from its pinned bytes')
    suite = read_json(case_path)
    case, = suite['cases']
    archive = read_json(archive_path)
    if archive['repeat'] != 2:
        raise ProtocolError('Original TRACE950 prefix lacks two repeated original captures')
    return case, validate_observations(archive, suite)[case['id']]


def capture(args, directory, spec):
    prior_spec, = read_json(field.CASES)['cases']
    basis = prior_spec['input']
    birth_case, birth = pinned_reference(stock.CASES, soil.SOURCE_ARCHIVE, BIRTH_ARCHIVE_SHA256)
    _, baseline = pinned_reference(soil.CASES, field.SOIL_ARCHIVE, basis['soil_archive_sha256'])
    save, session, primary = stock.sources(args.inputs, birth_case['input'])
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = stock.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader = soil.menus.glyphs.IngameMenuVision()
        cleanup.callback(reader.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        for key in ('assets_sha256', 'executable_sha256', 'engine_version'):
            if driver.metadata[key] != session[key]:
                raise ProtocolError(f'Original TRACE950 runtime differs in {key}')
        game = driver.work / 'game'
        rules, = (path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE950 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE950 selector has an unrelated slot')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        source_sha256 = basis['source_save_sha256']
        replay.private_source(copied, source_sha256)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, stock.TURN + 2100)
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        if loaded != birth['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace, outcome = route(driver, vision, reader, birth, baseline, spec)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = stock.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        if {**comparison, 'tiles_exact': observed['world_tiles'] == primary['world_tiles']} != birth['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        for path in (save, copied):
            replay.private_source(path, source_sha256)
        output = {'load': loaded, 'trace': trace, 'outcome': outcome,
                  'replayed_birth_checkpoints': [row['id'] for row in birth['trace']],
                  'replayed_field_checkpoints': [row['id'] for row in baseline['trace'][:field.PREFIX_COUNT]]}
        metadata = dict(driver.metadata, source_save_sha256=source_sha256, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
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
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE950 military terraform case')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    before = fingerprint()
    results = []
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, output = capture(args, directory, case['input'])
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 military terraform adapter changed during capture')
    write_response(dict(metadata, contract=request['cases'][0]['algorithm'], adapter_sha256=before), results)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original military terrain capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
