#!/usr/bin/env python3
"""Observe an original Super Former resuming retained Soil Enricher work."""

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
from state_trace import workshop_t950_terraform_cancel_original as cancel
from ui.vision import VisionError, consensus

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-terraform-restart.json'
DOCUMENT = HERE / 'workshop-t950-terraform-restart-contract.md'
SOURCE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t950-terraform-cancel.json'
soil, stock, original, prior = cancel.soil, cancel.stock, cancel.original, cancel.prior
replay, campaign, paint, glyph = cancel.replay, cancel.campaign, cancel.paint, cancel.glyph
SITE, SIZE = soil.SITE, soil.SIZE
BEGIN, END, RETAINED, WORK_BLUE = 957, 959, 4, (104, 140, 196)
SOIL, CONDENSER = 'CONSTRUCT SOIL ENRICHER (3 TURNS)', 'CONSTRUCT CONDENSER (5 TURNS)'
WAVES = (('society-power',), ('uhq-power', 'society-power'))
MATCHES = (('restart-issued', 'my3057'), ('my3058-restarted', 'my3058'), ('restart-completed', 'soil-enricher-completed'))


def fingerprint():
    digest = sha256(cancel.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SOURCE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(directory, spec):
    suite = read_json(cancel.CASES)
    case, = suite['cases']
    if (spec['cancellation_case'], spec['cancellation_archive_sha256'], spec['soil_archive_sha256'], spec['source_save_sha256'],
        spec['work_tile'], spec['starting_native_turn'], spec['ending_native_turn'], spec['retained_work']) != (
            case['id'], campaign.digest(SOURCE_ARCHIVE), case['input']['soil_archive_sha256'], case['input']['source_save_sha256'],
            SITE, BEGIN, END, RETAINED):
        raise ProtocolError('Original TRACE950 restart differs from the accepted cancellation source')
    archive = read_json(SOURCE_ARCHIVE)
    if archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != cancel.fingerprint():
        raise ProtocolError('Original TRACE950 restart requires the repeat-backed cancellation adapter')
    private, birth, continuous = cancel.sources(directory, case['input'])
    return private, birth, continuous, validate_observations(archive, suite)[case['id']]


class RestartMenuReader(soil.menus.glyphs.IngameMenuVision):
    def text(self, mask):
        try:
            return super().text(mask)
        except VisionError:
            ink = self.vision.ImageOps.invert(mask).getbbox()
            if not ink:
                raise
            tight = self.vision.ImageOps.expand(mask.crop(ink), 8, 255)
            readings = [self.vision.text(tight.resize((tight.width * scale, tight.height * scale),
                                                      self.vision.Image.Resampling.LANCZOS)) for scale in (2, 3, 4, 6, 7)]
            return consensus(readings)


def menu(image, vision, reader):
    current = soil.menus.observe(image, reader)
    child = current['child']
    if not child or child['parent_index'] != 5 or len(child['rows']) != 34:
        raise VisionError('Original TRACE950 restart Terraform submenu did not settle')
    items = [paint.element('main-menu', 'panel', 'Menu', current['menu_bounds'], 'painted-frame')]
    for entry in current['headers']:
        identity = 'terraform' if entry['index'] == 5 else f"menu-{entry['index']}"
        items.extend((paint.element(identity, 'option', entry['label'], entry['bounds'], 'painted-control', 'main-menu',
                                    selected=entry['active']),
                      paint.element(identity + '-label', 'text', entry['label'], entry['glyph_bounds'], 'glyph-pixels', identity)))
    items.append(paint.element('terrain-submenu', 'panel', 'Terraform', child['bounds'], 'painted-control', 'terraform'))
    clipped = {'minerals-advice', 'minerals-advice-line-1', 'minerals-advice-line-2'}
    advice = soil.sensor.tutorial_paint(image, vision, False)
    items.extend({**element, 'clipped': True} if element['id'] in clipped else element for element in advice)
    options = []
    for entry in child['rows']:
        label = entry.get('label')
        identity = {SOIL: 'soil-enricher', CONDENSER: 'condenser'}.get(label, f"terrain-{entry['index']}")
        if not label:
            items.append(paint.element(identity, 'separator', None, entry['bounds'], 'painted-control', 'terrain-submenu'))
            continue
        enabled = entry['tone'] == 'light'
        options.append({'id': identity, 'label': label, 'enabled': enabled})
        items.extend((paint.element(identity, 'option', label, entry['bounds'], 'painted-control', 'terrain-submenu', enabled=enabled),
                      paint.element(identity + '-label', 'text', label, entry['glyph_bounds'], 'glyph-pixels', identity)))
        if entry['right_glyph_bounds']:
            items.append(paint.element(identity + '-shortcut', 'text', None, entry['right_glyph_bounds'], 'glyph-pixels', identity))
    for key, label in (('soil-enricher', SOIL), ('condenser', CONDENSER)):
        if {'id': key, 'label': label, 'enabled': True} not in options:
            raise VisionError('Original TRACE950 restart forecast or enablement differs')
    return items, {'terrain_options': options, 'tutorial': 'mineral-production-advice'}


def working(image, vision, turn, remaining):
    items, _ = stock.map_view(image, vision, turn + 2100, True)
    items.extend(stock.preset.artillery.menu_button(image, vision.vision))
    ink = stock.earlier.probe.UNIT_INK
    labels = (('unit-name', (12, 638, 138, 655), ink, 'SUPER FORMERS'), ('unit-stats', (12, 654, 138, 669), ink, '(0-1-1, SUPER)'),
              ('unit-home', (12, 668, 138, 682), ink, 'RESPLENDENT OAK'), ('tile-elevation', (144, 621, 239, 637), ink, 'ELEV: 244M'),
              ('tile-terrain', (144, 637, 239, 651), ink, 'FLAT & ARID'), ('tile-nutrient', (144, 651, 239, 666), ink, 'NUTRIENT BONUS'),
              ('tile-improvement', (144, 666, 240, 680), ink, 'FARM'), ('unit-order-1', (12, 696, 138, 709), ink, 'CONSTRUCT SOIL'),
              ('unit-order-2', (12, 710, 138, 723), ink, 'ENRICHER'),
              ('unit-moves', (12, 682, 138, 696), (255, 0, 0), 'ALREADY MOVED'))
    for identity, area, color, label in labels:
        items.append(glyph(image, vision, identity, area, color, label, alternate=label.replace(')', '}')))
    painted = glyph(image, vision, 'turns-to-go', (10, 724, 134, 738), WORK_BLUE, f'TURNS TO GO: {remaining}')
    items.append({**painted, 'ink_rgb': list(WORK_BLUE)})
    return items, {'painted_work_remaining': remaining}


def route(driver, vision, reader, restart_reader, birth, continuous, previous):
    def observe(phase, painter, modal=0, turn=BEGIN):
        return soil.observe(driver, vision, phase, painter, turn, modal=modal)

    def click(point, key, xy):
        cancel.branch.click(driver, point, key, xy)

    checked = cancel.route(driver, vision, reader, birth, continuous)
    if checked != previous['trace'] or cancel.verify(checked, continuous) != previous['outcome']:
        raise ProtocolError('Original TRACE950 restart did not reproduce the accepted cancellation route')
    first = len(vision.trace) - 1
    current = checked[-1]
    if (current['worker']['work'], current['worker']['order_code'], current['world']['selection']) != (
            RETAINED, 0, {'mode': 1, 'selected_native_slot': 384}):
        raise ProtocolError('Original TRACE950 restart worker was not selected with retained work')
    click(current, 'map-menu', (60, 539))
    current = observe('restart-root-menu', lambda image: soil.terrain_menu(image, vision, reader, False))
    click(current, 'terraform', (27, 447))
    current = observe('restart-terraform-menu', lambda image: menu(image, vision, restart_reader), modal=1)
    click(current, 'soil-enricher', (254, 31))
    current = observe('restart-issued', lambda image: working(image, vision, BEGIN, 3))
    for turn, wave in enumerate(WAVES, BEGIN):
        click(current, 'turn-complete', (890, 583))
        for label in wave:
            pending = observe(f'{turn}-{label}', lambda image: soil.notice(image, vision, label), modal=1, turn=turn)
            click(pending, 'ok', (511, 432))
        if turn + 1 == END:
            current = observe('restart-completed', lambda image: soil.map_view(image, vision, END, 'enriched'), turn=END)
        else:
            current = observe('my3058-restarted', lambda image: working(image, vision, turn + 1, 2), turn=turn + 1)
    return vision.trace[first:]


def verify(trace, continuous):
    points = {row['id']: row for row in trace}
    baseline = {row['id']: row for row in continuous['trace']}
    start, root, picker, issued, progress, finish = (points[name] for name in (
        'next-year-after-cancel', 'restart-root-menu', 'restart-terraform-menu', 'restart-issued', 'my3058-restarted', 'restart-completed'))
    if (root['world'] != start['world'] or
            picker['world'] != {**start['world'], 'diplomacy': {**start['world']['diplomacy'], 'modal': 1}} or
            issued['worker'] != {**start['worker'], 'work': 8, 'movement_spent': 3, 'order_code': 5} or
            progress['worker'] != {**issued['worker'], 'runtime_id': 382, 'work': 12} or
            finish['worker'] != {**progress['worker'], 'runtime_id': 379, 'work': 0, 'order_code': 0} or
            (issued['painted_work_remaining'], progress['painted_work_remaining'], finish['painted_work_remaining']) != (3, 2, None)):
        raise ProtocolError('Original TRACE950 restart did not preserve and then advance the observed worker state')
    if (any(point['work_tile'] != start['work_tile'] for point in trace[:-1]) or
            (start['work_tile']['items'], finish['work_tile']['items']) != (537957378, 538481666) or
            finish['work_tile'] != baseline['soil-enricher-completed']['work_tile']):
        raise ProtocolError('Original TRACE950 restart tile changes differ from the verified original completion')
    for point in trace:
        if (point['work_site_viewport_point'], point['capital'], point['native_design_registry']) != (
                [576, 288], start['capital'], start['native_design_registry']) or (
                point['oak'], point['oak_native_minerals'], point['all_faction_energy']['player:1']) != (
                    {**start['oak'], 'minerals': point['native_turn'] - BEGIN + 4},
                    {**start['oak_native_minerals'], 'minerals_stored': point['native_turn'] - BEGIN + 4}, 0):
            raise ProtocolError('Original TRACE950 restart changed the work site or guarded city mineral scope')
    matched = []
    for name, old in MATCHES:
        if points[name]['world'] != baseline[old]['world']:
            raise ProtocolError(f'Original TRACE950 restart and uninterrupted native worlds differ at {name}')
        matched.append({'restart_checkpoint': name, 'uninterrupted_checkpoint': old})
    return {'tile': SITE, 'work_site_viewport_point': finish['work_site_viewport_point'], 'viewport_size': SIZE,
            'retained_work': start['worker']['work'], 'work_on_restart': issued['worker']['work'],
            'displayed_estimate_turns': 3, 'ordinary_turn_advances_after_restart': END - BEGIN,
            'finished_items': finish['work_tile']['items'], 'complete_worker': finish['worker'], 'native_world_matches': matched}


def capture(args, spec, directory):
    (save, session, primary), birth, continuous, previous = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 restart replay')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = stock.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader, restart_reader = soil.menus.glyphs.IngameMenuVision(), RestartMenuReader()
        cleanup.callback(reader.close)
        cleanup.callback(restart_reader.close)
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
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, stock.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != birth['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, reader, restart_reader, birth, continuous, previous)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = stock.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        if {**comparison, 'tiles_exact': observed['world_tiles'] == primary['world_tiles']} != birth['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        outcome = verify(trace, continuous)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'replayed_birth_checkpoints': previous['replayed_birth_checkpoints'],
                  'replayed_soil_checkpoints': previous['replayed_field_checkpoints'],
                  'replayed_cancellation_checkpoints': [row['id'] for row in previous['trace']], 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original TRACE950 Terraform restart case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 restart adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 restart failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
