#!/usr/bin/env python3
"""Measure original TRACE1030 Neutronium Armor eligibility, Apply and production."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import load_request, probe_request, write_response
from state_trace import t1000_repair_bay_original as workshop
from state_trace import t1030_neutronium_contract as contract
from state_trace import t1000_repair_catalogue_original as city_catalogue
from ui.vision import VisionError

source, require = workshop.source, workshop.require
original, prior, campaign = workshop.original, workshop.prior, workshop.campaign
oracle, rover, aero, paint = workshop.oracle, workshop.rover, workshop.aero, workshop.paint
CASES = contract.CASES
ARMOR = 'NEUTRONIUM ARMOR'
COMPONENTS = {'chassis': 'chassis_id', 'weapon': 'weapon_id', 'armor': 'armor_id',
              'reactor': 'reactor_id', 'abilities': 'ability_flags'}


def fingerprint():
    digest = sha256(city_catalogue.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def inputs(folder, fixture):
    manifest = fixture['source_seal']
    entries = read_json(prior.private_source(folder / manifest['name'], manifest['sha256']))['files']

    def sealed(pin):
        require(entries[pin['name']]['sha256'] == pin['sha256'], f'Owner seal differs for {pin["name"]}')
        return prior.private_source(folder / pin['name'], pin['sha256'])

    pin, settings, award = (fixture[key] for key in ('save', 'campaign', 'award'))
    save = sealed(pin)
    receipt, session, witness, award_world, audit = [read_json(sealed(row)) for row in
                                                     (pin['receipt'], settings['session'], fixture['source_world'],
                                                      award['world'], award['receipt'])]
    sealed(award['frame'])
    world = witness['state']
    actual_award = audit['award']
    require(actual_award['frame'] == award['frame'] and actual_award['checkpoint'] == award['world'] and
            actual_award['native_turn'] == award['native_turn'] and actual_award['original_modal'] == 1 and
            actual_award['paint']['technology']['text'] == 'MATTER COMPRESSION' and
            {entry['text'] for entry in actual_award['paint']['unit_advances']} ==
            {'NEUTRONIUM ARMOR (8)', 'FUEL NANOCELLS'} and
            award['technology_id'] not in audit['before']['human_owned_technologies'] and
            award['technology_id'] in actual_award['human_owned_technologies'], 'Matter Compression award provenance differs')
    require(save.stat().st_size == pin['byte_count'] and Path(receipt['path']).name == save.name and
            all(receipt[key] == pin[key] for key in ('sha256', 'byte_count', 'native_turn')) and
            [receipt[k] for k in ('completed_turns', 'year')] == [1030, 3131] and
            all(session[k] == settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) and
            session['source_sha256'] == campaign.digest(Path(campaign.__file__)), 'TRACE1030 original source differs')
    require(world['native']['turn'] == pin['native_turn'] and award_world['native']['turn'] == award['native_turn'] and
            all(award['technology_id'] in next(p for p in sample['native']['players'] if p['id'] == 1)['owned_tech_ids']
                for sample in (award_world, world)), 'Original save or Matter Compression ownership differs')
    return save, session, world


def options(point):
    return [item for item in point['locations']['elements'] if item['role'] == 'option']


def as_name(label):
    return source.design_name(label)


def read_armor(driver, trace, image, highlight=None):
    items, details = source.design_surface(driver, trace, image, True)
    _, _, definitions = source.design_snapshot(driver)
    for item in (item for item in items if item['role'] == 'option'):
        idx = item['native_id']
        if idx < len(definitions) and item['label'] is not None:
            item['native_definition'] = definitions[idx]
    eligible = [item for item in items if item.get('name_matches_definition') and item['role'] == 'option'
                and as_name(item['label']) == as_name(ARMOR)]
    require(len(eligible) <= 1, 'Original Neutronium Armor appears more than once')
    if highlight is not None and (not eligible or eligible[0]['highlighted'] != highlight):
        raise VisionError('Original Neutronium Armor focus paint has not settled')
    return items, {**details, 'eligible_armor': [item['native_id'] for item in eligible]}


def read_workshop(driver, trace, image):
    items, details = workshop.workshop(driver, trace, image)
    _, draft, definitions = source.design_snapshot(driver)
    items.append(workshop.layout.glyph(image, trace.vision, 'armor-metric', (248, 437, 347, 450),
                                       workshop.BLUE, 'armor'))
    prototype = next((item for item in items if item['id'] == 'prototype-quote'), None)
    if prototype is not None:
        # The three-digit quote and exclamation mark can be read as four digits in the full label.
        cost = workshop.numeric_quote(image, trace.vision, (558, 242, 580, 259), workshop.RED)
        details['quotes']['prototype'] = cost
        prototype['label'] = f'PROTOTYPE COST: {cost}!'
    return items, {**details, 'draft_armor': definitions[draft['armor_id']]}


def underlying(trace, point):
    return aero.canonical_world(workshop.predecessor.full_world(trace, point))


def choose_from_city(driver, trace, starting, registered):
    # The current campaign's Oak map helper derives its target from the live camera.
    base = trace.show_oak(driver, starting, 'oak-open', True)
    slot = base['city']['native_slot']
    oracle.click_center(driver, base, 'change')

    def read_catalogue(image, first=None, focus=None):
        items, details = city_catalogue.production_picker(driver, image, trace, slot)
        state = details['catalogue']
        if first is not None and state['first_index'] != first:
            raise VisionError('Original Oak catalogue page differs')
        if focus is not None and state['selected_index'] != focus:
            raise VisionError('Original design selection is not focused')
        target = [i for i, row in enumerate(state['options']) if row['native_id'] == registered['slot']]
        for item in (item for item in items if item['role'] == 'option' and item['native_id'] == registered['slot']):
            require(item['label'] == registered['name'], 'Original production card label differs from registered design')
            x, y, right, _ = item['bounds']
            title = paint.text(image, (x + 3, y + 4, right - 2, y + 33), (173, 196, 192), trace.vision)
            if title != registered['name'].upper():
                raise VisionError('Original armored design card glyph differs from its native name')
        return items, {**details, 'target_indices': target}

    opened = trace.measured(driver, 'oak-choose', read_catalogue)
    world = underlying(trace, base)
    if not opened['target_indices']:
        oracle.click_center(driver, opened, 'cancel')
        canceled = trace.measured(driver, 'oak-unavailable-canceled', lambda im: source.rocky.view(im, trace, True))
        require(underlying(trace, canceled) == world, 'Original no-design Cancel changed the world')
        return 'original-design-unavailable'
    target, = opened['target_indices']
    first = opened
    if target < opened['catalogue']['visible_capacity'] and opened['catalogue']['first_index'] != 0:
        source.key(driver, opened, 'Home')
        first = trace.measured(driver, 'oak-choose-home', lambda im: read_catalogue(im, 0))
    item_id = f'option-{target}'
    require(any(item['id'] == item_id for item in options(first)), 'Original design lies outside the measured page')
    oracle.click_center(driver, first, item_id)
    focused = trace.measured(driver, 'oak-design-focused', lambda im: read_catalogue(im, focus=target))
    require(underlying(trace, focused) == world, 'Original focus changed underlying world')
    oracle.click_center(driver, focused, 'ok')
    def city_queue(image):
        items, details = source.rocky.view(image, trace, True)
        items.append(prior.glyph(image, trace, 'active-design', (9, 637, 136, 655), (53, 61, 115),
                                 registered['name'].upper(), parent='production-pane'))
        return items, details

    queued = trace.measured(driver, 'oak-design-queued', city_queue)
    expected = deepcopy(world)
    base_row, = (row for row in expected['native']['bases'] if row['runtime_id'] == slot)
    project, = (row for row in expected['queues'] if row['base_slot'] == slot)
    base_row['project_id'] = project['project'] = registered['slot']
    require(underlying(trace, queued) == expected, 'Original queue confirmation changed other guarded native fields')
    queued['production_boundary'] = {'card_estimate': focused['catalogue']['options'][target]['details'][0],
                                     'city_minerals': queued['city']['minerals'],
                                     'city_mineral_surplus': queued['city']['mineral_fields']['mineral_surplus'],
                                     'faction_credits': queued['faction_credits']['player:1']}
    return 'original-design-queued'


def run_route(driver, trace, witnessed):
    start = trace.ready_map(driver, 'MY3131', 3131)
    baseline = underlying(trace, start)
    registry = baseline['prototype_registry']
    require(registry == witnessed['prototype_registry'], 'Original loaded design registry differs from sealed source')
    start['registry_count'] = len(registry)
    source.key(driver, start, 'u')
    opened = trace.measured(driver, 'workshop-open', lambda im: read_workshop(driver, trace, im))
    draft = opened['workshop_draft']
    slot = draft['slot']
    require(64 <= slot < 128 and slot not in {row['slot'] for row in registry} and draft['chassis_id'] in (0, 1, 2),
            'Original initial Workshop draft is not vacant and on land')
    oracle.click_center(driver, opened, 'armor')
    picker = trace.measured(driver, 'armor-picker', lambda im: read_armor(driver, trace, im))
    target = [item for item in options(picker) if item['native_id'] in picker['eligible_armor']]
    if not target:
        source.key(driver, picker, 'Escape')
        canceled = trace.measured(driver, 'armor-canceled', lambda im: read_workshop(driver, trace, im))
        require(underlying(trace, canceled) == baseline, 'Original armor Cancel changed the world')
        return 'original-neutronium-unavailable'
    option, = target
    x, y, right, bottom = option['bounds']
    point = [(x + right) // 2, (y + bottom) // 2]
    source.coast.COMPONENT.send_control(driver, ('move', *point))
    picker['pointer_motion'] = {'control': option['id'], 'viewport_point': point}
    focused = trace.measured(driver, 'armor-focused', lambda im: read_armor(driver, trace, im, True))
    oracle.click_center(driver, focused, option['id'])
    chosen = trace.measured(driver, 'neutronium-draft', lambda im: read_workshop(driver, trace, im))
    expected = {**draft, 'armor_id': option['native_id']}
    require(chosen['workshop_draft'] == expected and as_name(chosen['draft_armor']['name']) == as_name(ARMOR),
            'Original Neutronium Armor did not update only the vacant draft armor')
    require(not any(all(row[k] == expected[v] for k, v in COMPONENTS.items()) for row in registry
                    if 64 <= row['slot'] < 128), 'The proposed design duplicates an existing Gaian record')
    require(workshop.contract.elements(chosen)['apply']['enabled'] is True and
            all(underlying(trace, point) == baseline for point in trace.trace),
            'Original Apply was disabled or a previous action changed the world')
    oracle.click_center(driver, chosen, 'apply')
    applied = trace.measured(driver, 'neutronium-applied', lambda im: read_workshop(driver, trace, im))
    actual = underlying(trace, applied)
    delta = workshop.predecessor.prototype_delta(baseline, actual)
    require(not delta['changed'] and not delta['removed'] and len(delta['added']) == 1,
            'Original Apply did not preserve the registry')
    registered, = delta['added']
    require(registered['slot'] == slot and all(registered[k] == expected[v] for k, v in COMPONENTS.items()),
            'Original Apply did not add the observed Neutronium draft')
    applied['registry_delta'] = delta
    updated = {**baseline, 'prototype_registry': sorted([*registry, registered], key=lambda row: row['slot'])}
    require(actual == updated, 'Original Apply changed other native state')
    oracle.click_center(driver, applied, 'done')
    ready = trace.ready_map(driver, 'workshop-closed', 3131, world_map=True)
    require(underlying(trace, ready) == updated, 'Original Done changed the updated registry or other native state')
    return choose_from_city(driver, trace, ready, registered)


def capture(args, fixture, folder):
    save, session, witness = inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = oracle.Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        require(all(driver.metadata[k] == session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Original runtime differs from sealed source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        require(not any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()),
                'Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == fixture['campaign']['map_sha256'], 'Original startup map differs')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = workshop.load(driver, trace, folder, save, fixture)
        require(raw == witness['native'], 'Original TRACE1030 restored a different native world')
        end = run_route(driver, trace, witness)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'trace': trace.trace, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(CASES)
    require(not args.inputs.stat().st_mode & 0o077 and (args.pilot or load_request() == probe_request(suite)),
            'Original TRACE1030 requires its owner-only fixture')
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient space for fresh private original')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original raw captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE1030 capture: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    require(fingerprint() == digest, 'Original TRACE1030 reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'], award=case['input']['award'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
