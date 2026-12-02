#!/usr/bin/env python3
"""Record the original Former-to-Laser Apply and confirmed Oak production order."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_role_ability_original as role
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-role-apply'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
BASE_ARCHIVE = HERE / 'observations' / f'smacx-gog-2.0-{role.STEM}.json'
prior, dome, protected, stock = role.prior, role.dome, role.protected, role.stock
original, campaign, require = role.original, role.campaign, role.require
working, pair = role.working, role.pair
paint, component = role.paint, role.component
OAK = 36
TARGET = {'slot': 74, 'name': 'Recon Rover Mk2', 'chassis': 1, 'weapon': 1, 'armor': 0, 'reactor': 3,
          'capacity': 0, 'cost': 5, 'abilities': 0, 'obsolete': 0, 'flags': 269, 'prototyped': True}


def fingerprint():
    digest = sha256(role.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, BASE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, archive = read_json(role.CASES), read_json(BASE_ARCHIVE)
    case, = suite['cases']
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == role.fingerprint() and
            (campaign.digest(BASE_ARCHIVE), case['input']['source_save_sha256']) ==
            (spec['base_archive_sha256'], spec['source_save_sha256']), 'Original Apply needs the exact role-edit archive')
    source, _ = role.accepted(case['input'])
    return source, validate_observations(archive, suite)[case['id']]


def native_catalogue(driver):
    picker, widgets = dome.picker, dome.city.widgets
    with closing(dome.former.queue_geometry.QueueMemory(driver)) as memory:
        handle = memory.address(picker.PICKER_WINDOW)
        if (memory.word(handle) != memory.address(picker.PICKER_CLASS) or not memory.word(handle + widgets.WIN_VISIBLE) & 1 or
                memory.word(handle + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original Oak Choose Production is hidden')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(handle + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(handle + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + OAK * picker.anchors.BASE_RECORD_BYTES)
        require((owner, active, cols, rows, width, height, visible) == (1, address, 5, 4, 135, 108, 20) and
                0 <= selected < count <= 128 and 0 <= first < count, 'Original Oak catalogue city or geometry differs')
        lists = [dome.former.read_catalogue_list(memory, handle + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
    options = [{'id': i, 'label': label, 'details': [turns, effect]}
               for (i, label), (_, turns), (_, effect) in zip(*lists, strict=True)]
    return {'city_slot': OAK, 'selected': selected, 'first': first, 'visible': visible, 'options': options}


def catalogue(driver, image, vision, selected=None):
    picker, city = dome.picker, dome.city
    actual = native_catalogue(driver)
    if selected is not None and actual['selected'] != selected:
        raise VisionError(f"Original Oak production focus differs: {actual['selected']}")
    first, items = actual['first'], []
    for offset, option in enumerate(actual['options'][first:first + actual['visible']]):
        number = offset + first
        area = city.naval.native_cell_region(offset)
        x, y, r, _ = area
        name = f'option-{number}'
        focused = number == actual['selected']
        items.extend((paint.element(name, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['id'], selected=focused),
                      paint.element(f'{name}-label', 'text', option['label'], paint.bounds(
                          image, (x + 3, y + 5, r - 2, y + 36), picker.TITLE_COLORS | {(218, 134, 119)}),
                                    'native-text-and-glyphs', name)))
        for i, (low, high) in enumerate(((81, 94), (94, 107))):
            details = paint.bounds(image, (x + 2, y + low, r - 2, y + high), {picker.DETAIL_COLOR})
            items.append(paint.element(f'{name}-detail-{i}', 'text', option['details'][i], details,
                                       'native-text-and-glyphs', name))
        if focused:
            items.append(paint.element('focus-outline', 'selection-highlight', option['label'],
                                       paint.bounds(image, area, {picker.FOCUS_COLOR}), 'painted-highlight', name))
    for identity, area in picker.FOOTER:
        x, y, r, b = area
        items.extend(city.control(image, vision, identity, identity.upper(), area, (x + 5, y + 3, r - 5, b - 2)))
    for name, region, color in (('scroll-up', (865, 88, 887, 109), (53, 61, 115)),
                                ('scroll-down', (865, 476, 887, 502), (53, 61, 115)),
                                ('scroll-track', (860, 84, 891, 505), (28, 80, 99))):
        items.append(paint.element(name, 'button' if name != 'scroll-track' else 'scrollbar', None,
                                   paint.bounds(image, region, {color}), 'painted-control'))
    return items, {'oak_picker': actual}


def city_view(image, vision, queued):
    city = dome.city
    items = [dome.glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK')]
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    project_lines = []
    for index, (y1, y2) in enumerate(((638, 654), (654, 670), (670, 686)), 1):
        for color in ((235, 235, 235), (53, 61, 115)):
            text, ink = component.read_ink(image, (10, y1, 138, y2), color, vision.vision)
            if text:
                project_lines.append(text)
                items.append(paint.element(f'project-name-{index}', 'text', text, ink, 'glyph-pixels'))
                break
    expect_project = 'RECON ROVER MK2' if queued else 'TRANCE SCOUT INFANTRY'
    if ' '.join(project_lines) != expect_project:
        raise VisionError(f'Original Oak project paint differs: {project_lines}')
    turns = 18 if queued else 2
    items.extend((dome.glyph(image, vision, 'project-estimate', (27, 726, 122, 743), (68, 100, 160), f'TURNS: {turns}'),
                  dome.glyph(image, vision, 'mineral-intake', (445, 350, 527, 367), (144, 184, 228), '003-001',
                             alternate='003 - 001'),
                  dome.glyph(image, vision, 'mineral-surplus', (719, 350, 766, 367), (176, 212, 235), '= +002',
                             alternate='=+002')))
    return items, {'painted_project': expect_project, 'turn_estimate': turns, 'painted_minerals': {'intake': 3, 'support': 1, 'net': 2}}


def oak_map(driver, vision, image):
    items, _ = prior.probe.map_paint(image, vision, 3281)
    for identity, area, label in (
            ('capital-label', (280, 326, 395, 342), 'CHILDREN OF EARTH'),
            ('oak-label', (472, 326, 591, 343), 'RESPLENDENT OAK'),
            ('capital-projected-project', (280, 343, 396, 359), '(STOCKPILE ENERGY)'),
            ('oak-projected-project', (470, 343, 580, 357), '(RECON ROVER MK2)')):
        items.append(dome.glyph(image, vision, identity, area, (16, 228, 0), label))
    camera = dome.former.free.source.rover.map_camera.camera(driver)
    width = vision.sealed['native']['map']['width']
    sites = {'capital': prior.CAPITAL, 'oak': prior.OAK}
    projection = {key: {'tile_xy': tile, 'tile_viewport_point': dome.known.flight.projection(tile, camera, width)}
                  for key, tile in sites.items()}
    return items, {'camera': camera, 'city_projection': projection}


def production(driver, vision, loaded):
    point = loaded['city_projection']['oak']['tile_viewport_point']
    require(point == [720, 312], 'Original Oak map projection differs')
    message = driver.message_sequence
    driver.click(*point)
    receipt = read_json(vision.path / f'control-message-{message}.json')
    require((receipt['ok'], receipt['point'], receipt['messages'], receipt['target']['origin']) ==
            (True, point, [512, 513, 514], [0, 0]), 'Original Oak click delivery differs')
    loaded['input'] = {'control': 'oak-map-tile', 'click_viewport_point': point, 'messages': receipt['messages'],
                       'window_title': receipt['target']['title']}
    scope = vision.origin
    initial = pair.read_city(driver, vision, 'oak-city-before-change', 0, scope, lambda im: city_view(im, vision, False))
    prior.attach_click(driver, initial, 'change')
    opened = pair.read_city(driver, vision, 'oak-production-picker', 1, scope, lambda im: catalogue(driver, im, vision))
    picker = opened['oak_picker']
    offer = {'id': TARGET['slot'], 'label': TARGET['name'], 'details': ['18 turns', '2-1-2*3']}
    require(len(picker['options']) == 27 and (picker['first'], picker['selected'], picker['options'][1]) == (0, 2, offer),
            'Original Oak catalogue no longer offers the same measured card, focus or quote')
    prior.attach_click(driver, opened, 'option-1')
    focused = pair.read_city(driver, vision, 'oak-recon-rover-focused', 1, scope, lambda im: catalogue(driver, im, vision, 1))
    prior.attach_click(driver, focused, 'ok')
    updated = pair.replace_projects(scope, 72, TARGET['slot'], {OAK})
    queued = pair.read_city(driver, vision, 'oak-recon-rover-queued', 0, updated, lambda im: city_view(im, vision, True))
    require(queued['city_queues'][1] == {**initial['city_queues'][1], 'project': TARGET['slot']}, 'Original Oak order differs')
    prior.attach_click(driver, queued, 'close-city')
    vision.origin = updated
    vision.read_point(driver, 'role-production-map', 0, lambda im, _: oak_map(driver, vision, im))
    return {'offer': focused['oak_picker']['options'][1], 'offer_index': 1}


def route(driver, vision, baseline):
    def opening(image, draft):
        return role.roster_card(image, vision, *prior.workshop(driver, image, vision, draft, working.DEFAULT))

    loaded = vision.read_point(driver, 'loaded-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(role.FORMER_RECIPE in vision.worlds['loaded-map']['prototype_registry'], 'Original protected source lacks the selected Former')
    prior.attach_key(driver, loaded, 'design-workshop', 'u')
    opened = vision.read_point(driver, 'workshop-opened', 1, opening, working.INITIAL)
    prior.attach_click(driver, opened, 'roster-1')
    for witness in (vision.sealed, vision.origin):
        witness['prototype_registry'] = [{**entry, 'flags': 5} if entry['slot'] == role.FORMER['slot'] else entry
                                         for entry in witness['prototype_registry']]
    installed = role.draft_after(driver, vision, 'registered-former', 18)
    prior.attach_click(driver, installed, 'ability-1')
    valid = vision.read_point(driver, 'former-ability-picker', 2, lambda im, _: role.abilities(im, vision), role.FORMER)
    prior.attach_click(driver, valid, 'cancel')
    before = role.draft_after(driver, vision, 'former-picker-cancelled', 18)
    prior.attach_click(driver, before, 'weapon-slot')
    equipment = vision.read_point(driver, 'former-equipment-picker', 2, lambda im, _: role.equipment(im, vision), role.FORMER)
    prior.attach_click(driver, equipment, 'cell-0-1')
    changed = role.draft_after(driver, vision, 'changed-equipment', 1)
    for row, expected in zip(vision.trace, baseline['trace'][:7], strict=True):
        require({k: v for k, v in row.items() if k != 'input'} == {k: v for k, v in expected.items() if k != 'input'},
                f"Original former-to-Laser prefix differs at {row['id']}")
    prior.attach_click(driver, changed, 'apply')
    for witness in (vision.sealed, vision.origin):
        witness['prototype_registry'] = sorted([*witness['prototype_registry'], TARGET], key=lambda row: row['slot'])
    applied = role.draft_after(driver, vision, 'role-applied', 1)
    require(applied['draft'] == changed['draft'], 'Original Applied recipe differs from the accepted working draft')
    prior.attach_click(driver, applied, 'done')
    returned = vision.read_point(driver, 'role-workshop-done', 0, lambda im, _: pair.map_view(driver, vision, im))
    return {'registered_design': TARGET, **production(driver, vision, returned)}

def capture(args, spec, directory):
    source_spec, baseline = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(shutil.disk_usage(directory).free >= 4 * (2**30), 'Insufficient storage for protected original evidence')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(directory, {**source_spec, 'recon_view_flags': [197, 197]}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, source_spec)
        backups = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        require(loaded == baseline['load'] and isolation == baseline['isolation'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, backups)
        try:
            measured = route(driver, vision, baseline)
        except (ProtocolError, VisionError):
            driver.snapshot(directory / 'stopped.png')
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            with closing(original.NativeMemory(driver)) as memory:
                draft = stock.read_draft(memory, 1) if memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1 else None
            campaign.write_json(directory / 'stopped-world.private.json', {'world': world, 'draft': draft})
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(backups.iterdir()) == [backups / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace, **measured}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 role Apply case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original role-apply artifacts require owner-only permissions')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original role Apply case changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 role Apply capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
